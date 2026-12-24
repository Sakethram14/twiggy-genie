# Known limitations

**Not yet done**
- The language model path has never run against a real provider, only against a scripted fake one.
- The Docker image has not been built. Its steps were run by hand in a clean directory, as a non-root user.

**Food safety**
- Allergen data is what restaurants declare. Hidden ingredients and cross-contamination are unknown.
- Only eight allergens can be checked. "Fish" is inferred from dish names.
- There is no vegan label. Genie treats "vegan" as vegetarian without dairy and egg, which would miss honey.

**Consent**
- With a third-party assistant, the server can force the preview and the second step but cannot prove a person agreed.

**Rules engine**
- One dish per request: "two idlis and a dosa" needs the model.
- Hinglish covers common patterns only. No other languages.
- Limits are read by patterns, so an unusual phrasing can be missed. What was understood is always shown above the message
  box.

**Delivery and orders**
- Times use straight-line distance and a fixed speed. There is no traffic or routing.
- Addresses are free text. Without a shared location, times are calculated from the city centre.
- The simulator runs on a fixed schedule of 3.5 minutes. No restaurant can reject an order.
- No payment, refunds or scheduled orders.

**Platform**
- MCP access uses bearer tokens. Assistants that only support OAuth cannot connect yet.
- Live tracking polls the database every two seconds and keeps one function busy per viewer, for up to 3.5 minutes.
- No password reset or email verification.
