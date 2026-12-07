# Abhishek Hundalekar: Part D (Host: conversation and memory)

**File:** `app.py` (Streamlit app)

## What I built
- Intake form: cuisine, budget, diet or limits, when and how (dine in, pickup, delivery)
- Calls Part B `find_restaurants` and Part C `check_candidates` directly
- Shows dishes, prices, hours, action link, inspection info, and the required statements verbatim
- Chat refinement with keyword rules (cheaper, pickup, delivery, vegetarian, etc.)
- Short-term memory: running summary plus last 10 messages
- Sign-in with name and passcode (salted PBKDF2 hash) and a consent checkbox
- Saved profile in a local `profiles.json` (request, last picks, last choice); view and delete
- Follow-up question: "Which one did you choose?"
- Report a problem form that writes `reports.csv` for the Auditor

## Ethics measures
- Allergy, source, and inspection statements shown verbatim
- "Price unknown" shown when a price is missing
- Note shown when the price limit was relaxed
- Profile saved only with consent; user can view and delete it
- Notice that request text is sent to OpenAI

## Not built
- Supabase profiles (local file used instead)
- OpenAI chat in the Host (keyword rules used instead)
- Live Google checks (no API key, so restaurants show "not verified")

## Status
Final and tested end to end with real Scout and Checker.
