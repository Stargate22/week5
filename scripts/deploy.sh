
#!/usr/bin/env bash

# Deploy Jungle Chat to the cPouta server.
set -euo pipefail

REVISION="${1:?Commit SHA is required}"
APP_DIR=/opt/chatapp/app
VENV=/opt/chatapp/venv
SOCKET=/run/chatapp/gunicorn.sock
SNIPPET=/etc/nginx/snippets/chatapp.conf

cd "$APP_DIR"

echo "Installing Python dependencies"

if [ ! -d "$VENV" ]; then
    python3 -m venv "$VENV"
fi

"$VENV/bin/pip" install -r requirements.txt

echo "Updating the database schema"

sudo mariadb chatapp < deploy/sql/schema.sql

echo "Updating Nginx configuration"

sudo cp -p "$SNIPPET" "$SNIPPET.bak"
sudo install -m 644 deploy/nginx/chatapp.conf "$SNIPPET"

if ! sudo nginx -t; then
    echo "Invalid Nginx configuration. Restoring backup."
    sudo mv "$SNIPPET.bak" "$SNIPPET"
    exit 1
fi

sudo systemctl reload nginx
sudo rm -f "$SNIPPET.bak"

echo "Updating the systemd service"

sudo install -m 644 deploy/systemd/chatapp.service \
    /etc/systemd/system/chatapp.service

sudo systemctl daemon-reload
sudo systemctl enable chatapp

echo "$REVISION" > REVISION

echo "Restarting Jungle Chat"

sudo systemctl restart chatapp

echo "Checking the deployed version"

for attempt in $(seq 1 20); do
    if sudo curl -fsS --unix-socket "$SOCKET" \
        http://localhost/health | grep -qx "$REVISION"; then
        echo "Deployment successful: $REVISION"
        exit 0
    fi

    sleep 2
done

echo "Deployment verification failed"
sudo journalctl -u chatapp -n 50 --no-pager
exit 1
