# MVP Summit Feedback Process

## Overview

The MVP Summit Feedback system is a web-based tool designed to capture real-time feedback from MVPs during the summit. It provides multiple collection channels to meet attendees where they are — whether they're visiting a product booth, having a hallway conversation, or participating remotely online.

All feedback is **anonymous** and organized by product topic, making it easy for product groups to review and act on what they hear.

**Feedback Portal:** https://aka.ms/mvp-feedback

---

## Feedback Channels

### 🔗 Online Form (Home Page)

**URL:** https://aka.ms/mvp-feedback

**Who uses it:** Staff members and MVPs who receive a direct link.

**How it works:**
1. Share the URL with MVPs via email, chat, or the event platform.
2. The landing page displays a list of product topics (Foundry Agents, Observability, Foundry Models, etc.).
3. The MVP selects a topic, writes their feedback in the open text box, and submits.
4. A confirmation page appears thanking them for their input.

**Best for:** Remote attendees, post-session reflections, and asynchronous feedback collection. The link can remain active after the summit for follow-up thoughts.

**Staff effort:** Distribute the link or manually record feedback as it is given during sessions.

---

### 🎤 Voice Capture

**URL:** https://aka.ms/mvp-feedback/voice

**Who uses it:** Staff members who record live feedback from MVPs during networking, hallway conversations, or informal discussions.

**How it works:**
1. A staff member opens the voice page on their phone or tablet.
2. They select the relevant product topic from the dropdown.
3. They tap the microphone button to start recording.
4. The MVP speaks their feedback — it is transcribed in real time on screen.
5. The staff member reviews the transcription and taps "Submit Voice Feedback."

**Best for:** Capturing candid, in-the-moment feedback from conversations where typing would be awkward or disruptive. Great for hallway chats, lunch conversations, and networking events.

**Staff effort:** Minimal — select topic, tap record, tap submit. No training needed.

**Requirements:** The device must have an internet connection and microphone access. Works in Chrome, Edge, and other modern browsers.

---

### 🏢 Booth (Kiosk Mode)

**Booth Home URL:** https://aka.ms/mvp-feedback/booth


**Who uses it:** MVPs who visit product booths during the summit.

**How it works:**
1. A tablet is placed at each product booth, open to the booth home page.
2. The MVP taps the product topic they want to give feedback on.
3. A simplified, large-text feedback form appears.
4. The MVP types their thoughts and taps "Submit."
5. A thank-you animation appears, and the form automatically resets after 5 seconds for the next person.

**Best for:** High-traffic product booths where MVPs can leave quick, walk-up feedback without needing staff assistance.

**Staff effort:** Set up a tablet or laptop at the booth, open the URL, and walk away. The form handles everything — no monitoring needed.


## Accessing the Data (*Microsoft Only*)

### Admin Dashboard

**URL:** https://aka.ms/mvp-feedback/dashboard

The admin dashboard provides a centralized view of all collected feedback.

**How to log in:**
1. Navigate to the admin login page.
2. Enter the admin credentials.

**Dashboard features:**
- **Filter by topic** — View feedback for a specific product area.
- **Filter by source** — See which channel the feedback came from (online, voice, or booth).
- **Search by keyword** — Find feedback mentioning specific terms.
- **View details** — Click any feedback item to see the full text.
- **Export to CSV** — Download filtered feedback as a spreadsheet for analysis.
- **Export to JSON** — Download filtered feedback as structured data.

### Exporting Data

From the dashboard, use the **Export CSV** or **Export JSON** buttons in the top-right corner. Exports respect your current filters — if you've filtered to a specific topic, only that topic's feedback will be exported.

---

## Quick Reference

| Channel | URL | Audience | Staff Effort |
|---------|-----|----------|-------------|
| Online Form | `https://aka.ms/mvp-feedback/` | MVPs (via shared link) | Distribute link |
| Voice Capture | `https://aka.ms/mvp-feedback/voice` | Staff (records MVP speech) | Select topic, tap record |
| Booth (Kiosk) | `https://aka.ms/mvp-feedback/booth` | MVPs (walk-up at booths) | Set up tablet, open URL |
| Admin Dashboard | `https://aka.ms/mvp-feedback/dashboard` | Product group leads | Log in, filter, export |
