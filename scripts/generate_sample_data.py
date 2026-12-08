"""Generate demo results (app/sample_data/results.csv) and k6 login data (loadtest/students.json).

Usage: python scripts/generate_sample_data.py [num_students]
"""
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
random.seed(42)

FIRST = ["Aarav", "Vivaan", "Aditya", "Ananya", "Diya", "Ishaan", "Kavya", "Rohan", "Priya", "Arjun",
         "Sneha", "Rahul", "Meera", "Karan", "Pooja", "Nikhil", "Riya", "Siddharth", "Neha", "Yash",
         "Tanvi", "Harsh", "Aisha", "Manav", "Simran", "Kunal", "Anjali", "Varun", "Isha", "Dev"]
LAST = ["Sharma", "Verma", "Gupta", "Singh", "Kumar", "Patel", "Reddy", "Nair", "Iyer", "Das",
        "Mehta", "Joshi", "Chopra", "Bose", "Khan", "Yadav", "Mishra", "Agarwal", "Pandey", "Sinha"]
SUBJECTS = [("CSE301", "Operating Systems", 4), ("CSE302", "Computer Networks", 4),
            ("CSE303", "Database Management Systems", 4), ("CSE304", "Cloud Computing & DevOps", 3),
            ("CSE305", "Software Engineering", 3), ("HSS301", "Professional Communication", 2)]

rows, students = [], []
for roll in range(1, N + 1):
    reg = str(12300000 + roll)
    name = f"{random.choice(FIRST)} {random.choice(LAST)}"
    ability = random.gauss(68, 12)
    for code, subject, credits in SUBJECTS:
        marks = max(18, min(99, round(random.gauss(ability, 9))))
        rows.append([roll, reg, name, "B.Tech CSE", "5", code, subject, credits, marks])
    students.append({"roll": str(roll), "reg": reg})

out = ROOT / "app" / "sample_data" / "results.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["roll_no", "reg_no", "name", "program", "semester",
                "subject_code", "subject_name", "credits", "marks"])
    w.writerows(rows)

(ROOT / "loadtest" / "students.json").write_text(json.dumps(students))
print(f"Wrote {len(rows)} rows for {N} students -> {out}")
