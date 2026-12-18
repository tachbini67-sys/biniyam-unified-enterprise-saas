import os
from flask import Flask, render_template_string, jsonify

app = Flask(__name__)

# የHTML ኮዱ እዚህ ውስጥ በንጹህ ሁኔታ ተቀምጧል (Render ላይ ሲሰቀል ምንም ታግ እንዳይቆረጥ)
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="am">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BINIAI Enterprise v6.0</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #0f172a;
            color: #f8fafc;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
            margin: 0;
        }
        .container {
            background-color: #1e293b;
            padding: 2.5rem;
            border-radius: 12px;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
            text-align: center;
            max-width: 500px;
            width: 90%;
            border: 1px solid #334155;
        }
        h1 {
            color: #38bdf8;
            margin-bottom: 0.5rem;
        }
        p {
            color: #cbd5e1;
            line-height: 1.6;
        }
        .badge {
            display: inline-block;
            background-color: #10b981;
            color: #ffffff;
            padding: 0.25rem 0.75rem;
            border-radius: 9999px;
            font-size: 0.875rem;
            font-weight: bold;
            margin-top: 1rem;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>BINIAI Enterprise v6.0</h1>
        <p>biniyam-unified-enterprise-saas ሲስተም በተሳካ ሁኔታ እየሰራ ነው።</p>
        <div class="badge">● System Online</div>
    </div>
</body>
</html>"""


@app.route("/")
def home():
    return render_template_string(HTML_TEMPLATE)


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "version": "6.0"}), 200


if __name__ == "__main__":
    # Render የሚሰጠውን PORT በራስ-ሰር ይጠቀማል
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)