
# Jungle Chat - Week 5

Jungle Chat is a web-based AI chat application created for my Linux course.
The application runs on an existing Ubuntu server in CSC cPouta
and uses a locally hosted language model.

## Project Links

- [Live application](http://193.166.24.141/viikko5/)
- [Project documentation](http://193.166.24.141/viikko5/documentation)
- [Health endpoint](http://193.166.24.141/viikko5/health)
- [GitHub Actions](https://github.com/Stargate22/week5/actions)

## Technologies

- Ubuntu Linux
- Python and Flask
- Gunicorn
- Nginx
- MariaDB
- Ollama (qwen2.5:0.5b)
- HTML, CSS and JavaScript
- GitHub Actions
- Ruff and pytest

## Features

- Jungle-themed user interface
- Locally hosted AI model
- Streaming chat responses
- Persistent conversation history
- Separate browser sessions
- Automatic testing and deployment
- Links to previous weekly assignments

## Architecture

    Browser
        |
        v
    Nginx (/viikko5/)
        |
        v
    Gunicorn (Unix socket)
        |
        v
    Flask application
        |
        +-- Ollama (127.0.0.1:11434)
        |
        +-- MariaDB (127.0.0.1:3306)


## Project Structure

    jungle-chat/
    |-- .github/workflows/ci-cd.yml
    |-- deploy/
    |   |-- nginx/chatapp.conf
    |   |-- sql/schema.sql
    |   |-- systemd/chatapp.service
    |-- scripts/deploy.sh
    |-- static/
    |   |-- app.js
    |   |-- jungle-bg.jpg
    |   |-- style.css
    |-- templates/
    |   |-- index.html
    |   |-- documentation.html
    |-- app.py
    |-- db.py
    |-- test_app.py
    |-- requirements.txt
    |-- requirements-dev.txt
    |-- pyproject.toml
    |-- .gitignore
    |-- .gitattributes
    |-- README.md


## Local Development

Clone the repository:

    git clone https://github.com/Stargate22/week5.git
    cd week5

Create a Python virtual environment:

    python -m venv .venv

Activate the virtual environment on Windows:

    .\.venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements-dev.txt

Start the local development server:

    python -m flask --app app run --debug

Open http://127.0.0.1:5000 in your browser.

A running Ollama service with the qwen2.5:0.5b model
is required for local AI responses.

Without database configuration, the application uses
temporary in-memory conversation storage.

## Automated Testing

Run the code checker:

    ruff check .

Run the automated tests:

    python -m pytest

Expected results:

    All checks passed!
    12 passed

The tests do not require a running language model
or MariaDB server.

## Server Setup

The application runs on an existing Ubuntu server.

Before installation, check the available resources
and existing network services:

    free -h
    df -h /
    sudo ss -ltnp

Install the required packages:

    sudo apt update
    sudo apt install nginx mariadb-server python3-venv python3-pip rsync curl

Install Ollama using the official installation instructions:

https://ollama.com/download/linux

Download the language model:

    ollama pull qwen2.5:0.5b

### Linux Users and Groups

Create a dedicated non-login service user:

    sudo useradd --system --no-create-home --shell /usr/sbin/nologin chatapp

Create a separate group for Unix socket access:

    sudo groupadd --system chatapp-web
    sudo usermod -aG chatapp-web www-data

The separate group prevents Nginx from reading
the database credentials.

### Application Directories

    sudo mkdir -p /opt/chatapp/app
    sudo chown -R ubuntu:ubuntu /opt/chatapp
    sudo chmod 755 /opt/chatapp /opt/chatapp/app

Create the protected environment directory:

    sudo mkdir -p /etc/chatapp
    sudo chown root:chatapp /etc/chatapp
    sudo chmod 750 /etc/chatapp

### Database Setup

Create a separate MariaDB database and user.

    CREATE DATABASE chatapp CHARACTER SET utf8mb4;
    CREATE USER 'chatapp'@'localhost' IDENTIFIED BY 'REPLACE_WITH_SECURE_PASSWORD';
    GRANT SELECT, INSERT ON chatapp.* TO 'chatapp'@'localhost';

Use a strong, unique password instead of the placeholder.

The database schema is stored in:

    deploy/sql/schema.sql

The deployment script applies the schema automatically.

### Environment Configuration

Create the environment file:

    sudo nano /etc/chatapp/chatapp.env

Example configuration:

    DB_HOST=127.0.0.1
    DB_PORT=3306
    DB_NAME=chatapp
    DB_USER=chatapp
    DB_PASSWORD=REPLACE_WITH_SECURE_PASSWORD
    OLLAMA_URL=http://127.0.0.1:11434
    OLLAMA_MODEL=qwen2.5:0.5b
    HISTORY_LIMIT=10

Protect the environment file:

    sudo chown root:chatapp /etc/chatapp/chatapp.env
    sudo chmod 640 /etc/chatapp/chatapp.env

Never commit the actual environment file or password.

### Nginx Setup

Create the configuration snippet:

    sudo touch /etc/nginx/snippets/chatapp.conf

Add the following directive inside the existing
Nginx server configuration:

    include snippets/chatapp.conf;

Validate and reload Nginx:

    sudo nginx -t
    sudo systemctl reload nginx

The deployment script installs the actual configuration
from deploy/nginx/chatapp.conf.

### Systemd Service

The systemd configuration is stored in:

    deploy/systemd/chatapp.service

The deployment script installs and enables the service.

The service uses:

- User: chatapp
- Group: chatapp-web
- Supplementary group: chatapp
- Socket: /run/chatapp/gunicorn.sock

## GitHub Actions and Deployment

Create a separate SSH key pair for automated deployment.
Install the public key on the server and verify the
server's SSH host key.

Configure the following GitHub Actions repository secrets:

- CPOUTA_HOST
- CPOUTA_USER
- CPOUTA_SSH_KEY
- CPOUTA_KNOWN_HOSTS

The deployment user requires passwordless sudo access
for the deployment script.

Every push and pull request runs Ruff and pytest.

A successful push to the main branch automatically:

1. Transfers application files using SSH and rsync.
2. Installs Python dependencies.
3. Applies the database schema.
4. Validates and reloads Nginx.
5. Updates and restarts the chatapp service.
6. Verifies the deployed commit SHA.

The deployment script is located at:

    scripts/deploy.sh

No manual approval is required.

## Security

- Ollama listens on localhost.
- Gunicorn uses a Unix socket.
- The application runs as a non-login Linux user.
- Database privileges are limited to SELECT and INSERT.
- Nginx cannot read the environment file.
- SSH password authentication is disabled.
- Strict SSH host key checking is enabled.
- Deployment credentials are stored in GitHub Actions secrets.
- Passwords and private keys are excluded from Git.

SSH port 22 is publicly accessible because GitHub Actions
runners use changing IP addresses.

## Deployment Gate Verification

An intentionally failing test was added to verify
that failed tests prevent deployment.

Results:

    Lint: Passed
    Tests: 1 failed, 12 passed
    Deployment: Skipped

[Failed CI/CD run](https://github.com/Stargate22/week5/actions/runs/46173809546)

The running commit SHA remained unchanged:

    ed48e63104ef87483c88b2b9ab91b5bce013a1f6

The failing test was removed and automatic deployment
was successfully restored.

## Test Results

I tested the application both locally and on the server.

- Ruff and all 12 automated tests passed.
- Automatic deployment worked successfully.
- A failing test prevented deployment.
- The local AI model answered chat messages.
- Chat history was saved in MariaDB.
- Normal and incognito browser sessions had separate conversations.
- Database replication worked on server B.
- Ollama was not accessible from the internet.
- The application worked after rebooting the server.
- All previous weekly websites still worked.

## Previous Assignments

- [Week 1](http://193.166.24.141/)
- [Week 2](http://193.166.24.141/viikko2/)
- [Week 3](http://193.166.24.141/viikko3/)
- [Week 4](http://86.50.21.224/viikko4/)

## Image Credit

Jungle background illustration from Pixabay.

https://pixabay.com/illustrations/ai-generated-jungle-animals-cartoon-9192705/

Used under the Pixabay Content License.

## Documentation

Full project documentation, server evidence, resource
measurements, security settings, problems solved and
lessons learned are available on the Jungle Chat website.

[Read the full project documentation](http://193.166.24.141/viikko5/documentation)
