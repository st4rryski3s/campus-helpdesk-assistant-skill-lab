"""
data/sample_data.py
---------------------
Sample knowledge-base seeding script.

Run directly (`python data/sample_data.py`) or import `load_sample_articles()`
from the Streamlit app. Sample data is inserted ONLY when the articles table
is empty, so running this repeatedly never creates duplicates.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import db_utils  # noqa: E402

SAMPLE_ARTICLES = [
    {
        "title": "Connecting to Campus Wi-Fi",
        "category": "Wi-Fi & Network",
        "keywords": "wifi, wi-fi, connect, network, ssid, campus network, login",
        "content": (
            "To connect to the campus Wi-Fi network:\n"
            "1. Open Wi-Fi settings on your device and select the network 'ABC-CAMPUS-NET'.\n"
            "2. Enter your college roll number as the username and your college portal "
            "password when prompted.\n"
            "3. Accept the network certificate if prompted.\n"
            "4. Wait a few seconds for the connection to authenticate.\n"
            "If the network does not appear in the list, move closer to a campus access "
            "point and ensure Wi-Fi is enabled on your device."
        ),
    },
    {
        "title": "Troubleshooting Wi-Fi Connectivity Issues",
        "category": "Wi-Fi & Network",
        "keywords": "wifi not working, slow wifi, disconnect, weak signal, network troubleshooting",
        "content": (
            "If you are connected to campus Wi-Fi but experiencing issues:\n"
            "1. Toggle Wi-Fi off and on, then reconnect.\n"
            "2. Forget the network and reconnect using your credentials.\n"
            "3. Restart your device.\n"
            "4. Check if other devices nearby are also facing the issue — this may "
            "indicate an access-point outage rather than a device problem.\n"
            "5. Move to an area with a stronger signal (near an access point, away from "
            "thick walls).\n"
            "If the issue persists after these steps, report the access-point location "
            "to the IT helpdesk."
        ),
    },
    {
        "title": "College Account Password Reset Guidance",
        "category": "Password & Account",
        "keywords": "password reset, forgot password, account locked, change password",
        "content": (
            "To reset your college account password:\n"
            "1. Go to the college portal login page and click 'Forgot Password'.\n"
            "2. Enter your registered college email address.\n"
            "3. A password-reset link will be sent to that email address.\n"
            "4. Click the link and set a new password following the complexity rules "
            "(minimum 8 characters, at least one number and one special character).\n"
            "5. Log in with your new password.\n"
            "For security reasons, this assistant cannot reset your password directly "
            "or ask for your current password — always use the official reset link."
        ),
    },
    {
        "title": "Accessing the Learning Management System (LMS)",
        "category": "LMS & Academics",
        "keywords": "lms, learning management system, course portal, access lms, moodle",
        "content": (
            "To access the LMS:\n"
            "1. Navigate to the LMS URL provided by your department.\n"
            "2. Log in using your college email ID and portal password (the same "
            "credentials used for Wi-Fi and email).\n"
            "3. Your enrolled courses should appear on the dashboard within a few "
            "seconds of logging in.\n"
            "If a course you are enrolled in does not appear, contact your course "
            "coordinator — enrollment issues are handled at the department level, not "
            "by IT."
        ),
    },
    {
        "title": "LMS Login Troubleshooting",
        "category": "LMS & Academics",
        "keywords": "lms login failed, lms error, cannot login lms, lms not loading",
        "content": (
            "If you cannot log in to the LMS:\n"
            "1. Confirm you are using your full college email address, not just your "
            "username.\n"
            "2. Clear your browser cache and cookies, then try again.\n"
            "3. Try logging in using an incognito/private browser window to rule out "
            "browser extension conflicts.\n"
            "4. Confirm your account is not locked due to repeated failed attempts — "
            "wait 15 minutes before retrying.\n"
            "5. If the LMS page itself fails to load (not a login error), this may be a "
            "server-side outage; check the IT status page if available."
        ),
    },
    {
        "title": "College Email Configuration",
        "category": "College Email",
        "keywords": "email setup, outlook, configure email, college email, mail client",
        "content": (
            "To configure your college email on a mail client (e.g., Outlook or the "
            "default mail app):\n"
            "1. Add a new account and enter your full college email address.\n"
            "2. When prompted for server type, select IMAP (recommended) or the server "
            "settings specified by your department's IT notice.\n"
            "3. Enter your college portal password when prompted for the account "
            "password.\n"
            "4. Save and allow the client to sync — this may take a few minutes for the "
            "first sync.\n"
            "Webmail access is also available directly through a browser using the same "
            "credentials, without needing any client configuration."
        ),
    },
    {
        "title": "Examination Portal Access",
        "category": "Examination Portal",
        "keywords": "exam portal, examination login, exam access, hall ticket, exam seating",
        "content": (
            "To access the examination portal:\n"
            "1. Log in using your college roll number and portal password at the "
            "examination portal URL shared by the examination cell.\n"
            "2. Download your hall ticket / exam seating details from the dashboard once "
            "available (usually a few days before the exam).\n"
            "3. Ensure you access the portal using a supported browser (see Browser "
            "Troubleshooting article) to avoid layout or submission issues.\n"
            "The examination portal is only active during the scheduled "
            "registration/exam window; access outside this window is expected to be "
            "unavailable."
        ),
    },
    {
        "title": "Browser Troubleshooting for College Portals",
        "category": "Browser Troubleshooting",
        "keywords": "browser issue, page not loading, blank page, browser compatibility, chrome, firefox",
        "content": (
            "If a college portal (LMS, email, exam portal) is not loading correctly in "
            "your browser:\n"
            "1. Use an updated version of Google Chrome or Mozilla Firefox — older "
            "browser versions are not officially supported.\n"
            "2. Clear the browser cache and cookies for the site.\n"
            "3. Disable browser extensions temporarily, especially ad-blockers, and "
            "reload the page.\n"
            "4. Try the page in an incognito/private window.\n"
            "5. Confirm your internet connection is stable by loading another website.\n"
            "If the portal fails to load across multiple browsers and devices, this "
            "likely indicates a server-side issue rather than a browser problem."
        ),
    },
    {
        "title": "Laboratory Computer Problems",
        "category": "Laboratory Systems",
        "keywords": "lab computer, lab pc not working, lab login, laboratory systems",
        "content": (
            "If a laboratory computer is not responding or not booting correctly:\n"
            "1. Check that the power cable and monitor cable are firmly connected.\n"
            "2. Perform a hard restart by holding the power button for 5-10 seconds, "
            "then power on again.\n"
            "3. If the lab machine uses shared login credentials, confirm you are using "
            "the correct lab-specific username (different from your personal portal "
            "login).\n"
            "4. Note down the lab room number and system/seat number before reporting.\n"
            "Hardware faults (non-booting after a hard restart, physical damage) must be "
            "reported in person to the lab in-charge, as this assistant cannot diagnose "
            "hardware failures remotely."
        ),
    },
    {
        "title": "Software Installation and Access Issues",
        "category": "Software & Applications",
        "keywords": "software install, license, application not opening, software access",
        "content": (
            "For issues installing or accessing licensed academic software (e.g., IDEs, "
            "CAD tools, compilers):\n"
            "1. Confirm the software is listed in your department's approved software "
            "list — only approved software is licensed for lab/personal use.\n"
            "2. Download installers only from the official department-provided link, "
            "never from third-party sites.\n"
            "3. If a license-key prompt appears, use the department-issued key; do not "
            "share this key with other students.\n"
            "4. Restart your system after installation before first use.\n"
            "If the software still fails to open after installation, note the exact "
            "error message shown and report it to the lab in-charge or IT helpdesk."
        ),
    },
]
# Note: no "fake unsupported" article is seeded here on purpose. An earlier
# version included a placeholder "Unsupported: Personal Device Hardware
# Repair" article to test escalation, but testing showed it backfired: its
# own keywords ("repair", "screen", "device") caused it to be retrieved as a
# real match for genuinely out-of-scope questions (e.g. "fix my broken phone
# screen"), scoring above the relevance threshold and causing the assistant
# to answer as if grounded — even leaking its internal "this is a test
# article" text to the student. Escalation is correctly tested instead by
# asking a genuinely unrelated question against this clean 10-article base
# (see Prompt 5 testing notes in the project report).


def load_sample_articles() -> dict:
    """
    Inserts the sample articles ONLY if the articles table is currently empty.
    Returns a small status dict so the calling UI can show a message.
    """
    db_utils.initialize_database()
    existing_count = db_utils.count_articles()
    if existing_count > 0:
        return {"inserted": 0, "skipped": True, "reason": f"{existing_count} articles already exist."}

    inserted = 0
    for article in SAMPLE_ARTICLES:
        result = db_utils.insert_article(
            title=article["title"],
            category=article["category"],
            content=article["content"],
            keywords=article["keywords"],
        )
        if result.get("success"):
            inserted += 1

    return {"inserted": inserted, "skipped": False, "reason": None}


if __name__ == "__main__":
    status = load_sample_articles()
    if status["skipped"]:
        print(f"Skipped seeding — {status['reason']}")
    else:
        print(f"Inserted {status['inserted']} sample articles into {db_utils.DB_PATH}")
