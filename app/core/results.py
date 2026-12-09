"""Result lookup (cache-first), publishing and CSV import."""
import time

from psycopg2.extras import execute_values

from . import cache, db, metrics, traffic

REQUIRED_COLUMNS = ["roll_no", "reg_no", "name", "program", "semester",
                    "subject_code", "subject_name", "credits", "marks"]

# (min marks, grade, grade point)
GRADES = [(90, "O", 10), (80, "A+", 9), (70, "A", 8), (60, "B+", 7),
          (50, "B", 6), (45, "C", 5), (40, "P", 4), (0, "F", 0)]

DEFAULT_EXAM = "End Semester Examination - December 2026"


def grade_for(marks):
    for cutoff, g, gp in GRADES:
        if marks >= cutoff:
            return g, gp
    return "F", 0


# ---------- settings ----------
def get_setting(key, default=None):
    with db.cursor() as cur:
        cur.execute("SELECT value FROM settings WHERE key=%s", (key,))
        row = cur.fetchone()
    return row["value"] if row else default


def set_setting(key, value):
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO settings(key, value) VALUES (%s, %s) "
            "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
            (key, str(value)))
    cache.flush("portal:")


def portal_status():
    """Is the portal published, and what exam is it? Cached for 10s so a traffic spike doesn't hit the DB."""
    status = cache.get_json("portal:status")
    if status is None:
        status = {
            "published": get_setting("published", "false") == "true",
            "exam": get_setting("exam_name", DEFAULT_EXAM),
            "published_at": get_setting("published_at", ""),
            "waiting_room": get_setting("waiting_room", "false") == "true",
            "capacity": int(get_setting("capacity", "200") or 200),
        }
        cache.set_json("portal:status", status, ttl=10)
    return status


# ---------- lookup ----------
def lookup(roll_no, reg_no):
    """Return (result_dict or None, source) where source is 'cache' or 'db'."""
    roll_no, reg_no = roll_no.strip(), reg_no.strip()
    start = time.perf_counter()
    key = f"result:{roll_no}:{reg_no}"
    data = cache.get_json(key)
    source = "cache"
    if data is None:
        source = "db"
        with db.cursor() as cur:
            cur.execute(
                "SELECT * FROM results WHERE roll_no=%s AND reg_no=%s ORDER BY subject_code",
                (roll_no, reg_no))
            rows = cur.fetchall()
        data = _build(rows) if rows else {}
        # Cache misses briefly too, so repeated wrong guesses don't hammer the DB.
        cache.set_json(key, data, ttl=3600 if data else 60)

    elapsed = time.perf_counter() - start
    metrics.LOOKUP_SECONDS.labels(source).observe(elapsed)
    traffic.record_lookup(source, elapsed)
    metrics.LOOKUPS.labels("found" if data else "not_found", source).inc()
    return (data or None), source


def _build(rows):
    first = rows[0]
    subjects, total_credits, weighted, total_marks = [], 0, 0, 0
    for r in rows:
        g, gp = grade_for(int(r["marks"]))
        subjects.append({
            "code": r["subject_code"], "name": r["subject_name"],
            "credits": int(r["credits"]), "marks": int(r["marks"]),
            "grade": g, "gp": gp,
        })
        total_credits += int(r["credits"])
        weighted += int(r["credits"]) * gp
        total_marks += int(r["marks"])
    return {
        "roll_no": first["roll_no"], "reg_no": first["reg_no"], "name": first["name"],
        "program": first["program"], "semester": first["semester"],
        "subjects": subjects,
        "total_marks": total_marks, "max_marks": 100 * len(subjects),
        "percentage": round(total_marks / len(subjects), 2),
        "sgpa": round(weighted / total_credits, 2) if total_credits else 0.0,
        "credits": total_credits,
        "passed": all(s["gp"] > 0 for s in subjects),
    }


# ---------- admin ----------
def validate(df):
    errors = []
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return [f"Missing columns: {', '.join(missing)}"]
    if df.empty:
        return ["The file has no rows."]
    for col in ("credits", "marks"):
        bad = df[~df[col].astype(str).str.strip().str.fullmatch(r"\d+")]
        if not bad.empty:
            errors.append(f"'{col}' must be a whole number (first bad row: {bad.index[0] + 2}).")
    if not errors:
        out_of_range = df[(df["marks"].astype(int) < 0) | (df["marks"].astype(int) > 100)]
        if not out_of_range.empty:
            errors.append(f"marks must be 0-100 (first bad row: {out_of_range.index[0] + 2}).")
    dupes = df[df.duplicated(["roll_no", "subject_code"], keep=False)]
    if not dupes.empty:
        errors.append(f"Duplicate roll_no + subject_code pairs ({len(dupes)} rows).")
    return errors


def replace_all(df):
    rows = [tuple(str(r[c]).strip() for c in REQUIRED_COLUMNS) for _, r in df.iterrows()]
    with db.cursor() as cur:
        cur.execute("TRUNCATE results")
        execute_values(cur, f"INSERT INTO results ({', '.join(REQUIRED_COLUMNS)}) VALUES %s", rows,
                       page_size=1000)
    cache.flush("result:")
    metrics.ADMIN_ACTIONS.labels("upload_results").inc()
    return len(rows)


def stats():
    with db.cursor() as cur:
        cur.execute("""
            SELECT COUNT(DISTINCT roll_no) AS students,
                   COUNT(DISTINCT subject_code) AS subjects,
                   COUNT(DISTINCT roll_no) FILTER (WHERE marks < 40) AS with_backlog
            FROM results""")
        s = cur.fetchone()
    s["pass_pct"] = round(100 * (s["students"] - s["with_backlog"]) / s["students"], 1) if s["students"] else 0
    return s
