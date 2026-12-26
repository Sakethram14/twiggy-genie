# Known limitations

**Not yet done**
- The Docker image has not been built. Its steps were run by hand in a clean directory, as a non-root user.

**Food safety**
- Allergen data is what restaurants declare. Hidden ingredients and cross-contamination are unknown.
- Only eight allergens can be checked. "Fish" is inferred from dish names.
- There is no vegan label. Genie treats "vegan" as vegetarian without dairy and egg, which would miss honey.

**Consent**
- With a third-party assistant, the server can force the preview and the second step but cannot prove a person agreed.

**Language model**
- Answers take several seconds: 4.5 at the median and 11 at p95 in the full run.
- The live site uses Gemini's free tier. It is reported to allow about 500 calls a day and 15 a minute, roughly 100 orders a
  day. Beyond that the rules engine answers, and the app says so.
- On that tier Google may use what it receives to improve its products. Genie sends messages, city, diet, allergies and
  budget. It never sends the saved address, a token or a confirmation id. The chat screen says this.
- The model may answer the same request differently next time. The limits, the preview and the yes do not depend on it.

**Rules engine**
- One dish per request: "two idlis and a dosa" needs the model. So do moods ("something comforting") and exclusions that are
  not allergens ("biryani but not mutton").
- Hinglish covers common patterns only. No other languages.
- Limits are read by patterns, so an unusual phrasing can be missed. What was understood is always shown above the message
  box.

**What Genie writes**
- Prices in the text are checked against the tools. Ratings and delivery times in the text are not. The cards, cart and preview
  always show the real values.

**Voice**
- Works where the browser has speech recognition: Chrome, Edge and Safari, not Firefox. Checked with a simulated engine in
  automated tests; accents and noise depend on the browser.
- Chrome sends audio to Google to transcribe it.

**Delivery and orders**
- Which dishes suit which time of day is our own list. The dataset does not say.
- Times use straight-line distance and a fixed speed. There is no traffic or routing.
- Addresses are free text. Without a shared location, times are calculated from the city centre.
- The simulator runs on a fixed schedule of 3.5 minutes. No restaurant can reject an order.
- No payment, refunds or scheduled orders.

**Platform**
- MCP access uses bearer tokens. Assistants that only support OAuth cannot connect yet.
- Live tracking polls the database every two seconds and keeps one function busy per viewer, for up to 3.5 minutes.
- No password reset or email verification.
