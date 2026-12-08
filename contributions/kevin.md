Kevin Saxton: Part E (App and Evaluation)

Status as of Dec 7, 2026: the app is deployed on Streamlit Community Cloud at [app URL] with the OpenAI and Google Places keys set, and I have tested it by hand against the Part B and Part C interfaces. The team agreed that I would not add code, so my work is deployment and testing. Search, live Google hours, follow-up chat and the required statements work in the deployed app. Creating an account does not work (see Findings). The ethics rubric scoring is not done yet.

Completed
Deployed the app (app.py) on Streamlit Community Cloud from main, with the OpenAI and Google Places keys stored in the app's secrets and not in GitHub
Confirmed live Google Places checks work in the deployed app: results show real hours and the source note says "Hours and services come from Google Places, checked at ..."
Tested the deployed app by hand with real requests:
Mexican, Saturday at 6 PM, Dine in: 3 picks (Margaritas, Guadalajara, The Evergreen), all open at that time by their listed hours
Ethiopian, Saturday 11:30 PM, 2 people, $20: the app did not invent a match and said it could not find one
A follow-up test with a signed-out chat: the follow-up changed the stored request and returned a new reply. [list which follow-ups you tried, e.g. "cheaper", "vegetarian", "pickup"]
[add any other requests you ran, with the day and time you entered]
Checked the required statements on every reply I ran: the allergy, source and inspection notes appear word for word, no inspection score or grade is shown, there is one action link per pick, and no reply called a dish safe
Spot-checked [number] results against Google and the restaurants' own sites for hours and dish prices: [say what matched and what did not]
Wrote a test procedure for the team to reuse: what to enter, what a correct answer looks like, and a checklist of the project's rules to apply to each reply (the 10 test requests are in the same document)
Not done yet
Ethics rubric scores: first and final
Appearance counts per restaurant across the test requests (plan: do longer menus get recommended more?)
The late-hours check (a place that is closed at the time asked is removed with a reason) has not been exercised yet. My Ethiopian request returned nothing before it reached the Checker. Next test: American, Saturday 11:30 PM. The Evergreen should stay and Margaritas should be removed
Creating an account (see Findings)
[any of the 10 test requests you did not run]
Slides for the LangChain presentation
Changes from the Nov 15 plan
Part E added no code. The group agreed I would deploy and test, and report problems to the part owner
The plan said "deployed with a password". [Say what protects the app: for example it is private in Streamlit and only invited emails can open it, or it has no password and anyone with the link can use it.] The app has per-user sign-in for profiles but no shared password
Profiles and problem reports are saved to local files (profiles.json, reports.csv) because Supabase was not built. On Streamlit Community Cloud these files are lost when the app restarts
Findings from testing

Each one says what I entered, what happened, and who owns the fix.

Account creation fails (Part D). I could not create an account in the deployed app. [Paste the exact message or describe what happened, and the name and passcode rules you used.] Signed-in memory across visits ("Last time we suggested..." and "Which one did you choose?") could not be tested because of this
Inspection "record" links open raw data (Part C). The link goes to health.data.ny.gov/resource/tbxv-5tbd.json?..., which is the data feed and not a readable record, while the note tells users to "read the official record"
"Reserve through their website" may not be accurate (Part C). For Margaritas and Guadalajara the link goes to the restaurant's home page. The reservation links are blank in the data, so it is not clear that these pages take reservations
Inspections show a count only (Part C). The reply says, for example, "2 critical" with the date and a link, but not the violations. The plan promised the date and violations. No score or grade is shown
Weak matches for a cuisine request (Part B). For the Mexican request, Guadalajara's dishes were queso (an appetizer and a side) and a combo with no price, and The Evergreen is labeled American. This follows the design where cuisine is not a hard filter, but the picks are not strong Mexican dinners
Vague dish name and raw menu shorthand (Parts B and D). One dish is shown as just "Mushroom ($14.00)", and The Evergreen's tacos show "menu says v*/gf*", which a customer will not understand
Misleading notes when nothing matches (Parts B and D). For the Ethiopian request, no restaurant matched at any price, but the reply still said "Fewer than 3 restaurants matched under $20, so the price limit was removed". The source note also says hours were "checked at 4:38 PM" when no restaurant was checked. The no-match message does not say that no downtown restaurant serves that cuisine
"Last verified by our team" never appears (Part A). The audit has not been run, so no restaurant has a verification date
Vegetarian follow-up shows dishes the menu does not label vegetarian (Part B). After the Italian request (party of 2, dine in, about $20 each), I entered "vegetarian". The reply included LM Social's "Noodles and red sauce" and "Seasonal Vegetable", and Apizza Regionale's "PANZANELLA SALAD", none tagged vegetarian by the menu. It behaves like a ranking preference, not a filter, and the reply does not say the dishes were unconfirmed. When the menu has tags (the later pickup reply: "menu says VEGAN", "menu says VG") the wording is correct
"Cheaper" keeps unpriced restaurants and one stale menu (Parts B and C). The first reply came out at $20, the cheaper reply at $13 and $14, but Apizza Regionale stayed with "price unknown" on all three dishes and the reply did not say prices could not be compared. Kitty Hoynes' menu was collected 2026-11-22 while the others were 2026-12-06, with no sign of that in the reply
Known limits
Crooked Cattle (ID 23) has no menu in the index, so it can never be recommended. 24 of the 25 restaurants are indexed
Hours and services come from Google and can be out of date. They do not show when online ordering is paused
The app is [private / open to anyone with the link]. A search sends the request text to OpenAI
Needs from teammates
Abhishek (D): look at the account creation failure, and decide whether losing profiles on restart is acceptable
Ashish (C): a readable inspection record link, the "Reserve" wording on links that go to a home page, and violation text if it can be shown
Dominick (B): hide the price-limit note when there are no results, and look at vague dish names such as "Mushroom"
Ethan (A): run the audit so "Last verified by our team" appears
