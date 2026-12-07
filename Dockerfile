# NOTES TO SELF: this is the recipe Docker follows to build a box that
# holds my app. Each line is one step, run from top to bottom.

# Start from a tiny Linux box that already has Python 3.14 on it
# (same Python version I use on my laptop, so it should behave the same).
FROM python:3.14-slim

# PYTHONUNBUFFERED makes print() lines show up in the logs right away.
# Without it my HIT/MISS prints could show up late or not at all.
# PYTHONDONTWRITEBYTECODE stops Python making .pyc cache files in the box.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# All the next commands run inside this folder in the box.
WORKDIR /app

# I copy ONLY requirements.txt first and install the libraries, then copy
# my code after. Docker remembers finished steps, so if I only change my
# code later it skips the slow install step and rebuilds much faster.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy in my actual code (just the hunter folder, not tests or .venv).
COPY hunter ./hunter

# Make a normal user and switch to it, so the app doesn't run as root
# (root = all powerful, which is risky if someone ever breaks into the app).
RUN useradd --create-home appuser
USER appuser

# This is just a label saying "this app listens on port 8000".
# It doesn't actually open anything.
EXPOSE 8000

# How to start the app. Two things differ from what I type on my rig:
#  1. --host 0.0.0.0 : 127.0.0.1 only accepts visitors from inside the box
#     itself, so nobody outside could reach it. 0.0.0.0 means "listen on
#     every network connection" so traffic from outside can get in.
#  2. --port ${PORT:-8000} : Render tells the app which port to use through
#     an environment variable called PORT. If there isn't one (like on my
#     rig) it falls back to 8000.
# No --reload here, that's only for developing. "exec" makes uvicorn take
# over from the shell, so it gets stop signals properly.
CMD ["sh", "-c", "exec uvicorn hunter.main:app --host 0.0.0.0 --port ${PORT:-8000}"]


