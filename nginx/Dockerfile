FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY upstream/ /etc/nginx/upstream/
COPY switch.sh /switch.sh
# Start pointing at blue; "none" tells deploy.sh nothing has been deployed by Jenkins yet.
RUN chmod +x /switch.sh \
 && cp /etc/nginx/upstream/blue.conf /etc/nginx/upstream/active.conf \
 && echo none > /etc/nginx/upstream/color
