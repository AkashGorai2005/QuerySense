from app import create_app

app = create_app()

if __name__ == "__main__":
    # Local development only: not an internet-facing production server.
    app.run(host="127.0.0.1", port=5000, debug=False)
