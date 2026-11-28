
# Jungle Chat - Week 5

Jungle Chat is a web-based AI chat application created for my Linux course.
The application runs on my CSC cPouta server and uses a local language model.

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
- Conversation history stored in MariaDB
- Separate browser sessions
- Automatic testing and deployment
- Links to previous weekly assignments

## Architecture

Browser -> Nginx -> Gunicorn -> Flask

Flask connects to Ollama and MariaDB.
Gunicorn uses a Unix socket instead of a public network port.

## Local setup

Create a Python virtual environment:

    python -m venv .venv

Activate the virtual environment on Windows:

    .\.venv\Scripts\Activate.ps1

Install the dependencies:

    python -m pip install -r requirements-dev.txt

Start the local development server:

    python -m flask --app app run --debug

Open http://127.0.0.1:5000 in your browser.

A running Ollama service with the qwen2.5:0.5b model is required
for local chat responses.

## Testing

Run the code checker:

    ruff check .

Run the automated tests:

    python -m pytest

The tests do not require a running language model or MariaDB.

## Server setup

The application uses a dedicated Linux service user called chatapp.
It also uses a separate MariaDB database and database user.

Database credentials are stored on the server in:

    /etc/chatapp/chatapp.env

The application is deployed to:

    /opt/chatapp/app

The Nginx configuration, systemd service and database schema
are stored in the deploy directory.

## CI/CD

GitHub Actions runs Ruff and pytest on every push and pull request.

Successful pushes to the main branch are automatically deployed
to the cPouta server using SSH and rsync.

The deployment script updates the application, installs dependencies
and restarts the chatapp service.

The health endpoint returns the Git commit SHA of the running version.

## Security

- Ollama listens on localhost.
- Gunicorn uses a Unix socket.
- The application runs as a non-login Linux user.
- Database permissions are limited to SELECT and INSERT.
- SSH deployment credentials are stored in GitHub Actions secrets.
- Passwords and private keys are excluded from Git.

## Image credit

Jungle background illustration by PrintOnDemandLibrary on Pixabay.

https://pixabay.com/illustrations/ai-generated-jungle-animals-cartoon-9192705/

Used under the Pixabay Content License.

