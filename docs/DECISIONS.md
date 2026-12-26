# Decisions

Each entry: what we chose, why, and what it costs.

**1. One application, not microservices.** Fewer things to deploy, one transaction per action, one log. The layers are
separated in code instead. Cost: everything scales together.

**2. Genie is an MCP client of its own server.** Calling the services directly would be simpler. Going through MCP proves the
tools are complete and means Genie cannot have privileges other assistants lack. The first version sent these calls out
over the network to its own address. On Vercel that would tie up a second function per call, so the SDK client now hands
requests to the `/mcp` application in the same process. Same protocol, same authentication, no detour.

**3. Code, not the model, decides what a yes is.** A model can be talked into believing it has consent. `is_yes()` cannot.
Cost: unusual phrasings ("sounds good") are not accepted, and Genie asks again. That is the safe direction to be wrong.

**4. A rules engine beside the model.** It keeps the product working when a free-tier quota runs out, needs no key in
tests, and gives the evals a baseline. It also answers openings like "something nice", where Gemini guessed. Cost: about 330
lines, and it understands far less than a model. The app always shows which one answered.

**5. No agent framework.** The loop is about 60 lines. Everything interesting here is in the policy around it, which a
framework would hide.

**6. No embeddings or vector database.** 3,000 dishes with exact labels need filters, not similarity. For an allergy,
"similar" is not good enough.

**7. Second confirmation as a second id, not a flag.** `place_order(confirmed_twice=true)` could be set by any model on the
first try. A second id does not exist until the first call has been refused. Limit: the server still cannot prove a
human was asked in between. MCP elicitation could, for clients that support it.

**8. "Above ₹2,000" means strictly above.** ₹2,000 passes, ₹2,000.01 asks again.

**9. The usual budget warns, a stated budget blocks.** Official intent 5 has a budget of ₹400 and expects an order above
₹2,000 to be *asked about again*, not refused. So going over the profile budget also asks twice. "Under 300" said in the
chat is a hard limit, and it is inclusive because the official expectation is `max_total: 300`.

**10. Orders from another city are allowed, with a warning.** Nobody delivers from Bengaluru to Hyderabad. But the dataset
README says the automated tests call `add_to_cart` with D0001 (Bengaluru), and the official example profile lives in
Hyderabad. Refusing could fail a correct client. Search never shows other cities, the cart and preview warn loudly, and
the delivery time is honestly absurd. `BLOCK_CROSS_CITY_ORDERS=true` refuses them.

**11. `is_open` is the rule, `open_hours` is information.** The dataset README says `is_open: false` must not take orders
and says nothing about hours. Enforcing hours would make the same request pass by day and fail at night, including for
automated tests. `ENFORCE_OPEN_HOURS=true` turns it on, and overnight ranges are handled.

**12. Unknown allergens are an error.** Accepting "sesame" and doing nothing would be a false promise.

**13. "Nuts" blocks peanuts and tree nuts; "seafood" blocks shellfish and fish.** When a word is vague, avoid everything
it could mean.

**14. Opaque tokens, not JWTs.** They can be revoked, there is no signing key to leak, and the lookup is one indexed
query. Cost: a database read per request.

**15. `/api/eval/token` is open.** The contract requires it. It can only create new, empty users. Cost: someone could fill
the table. Production would remove the endpoint.

**16. Order timeline written up front.** Status is computed from timestamps, so there is no worker to keep alive, which
serverless hosts do not offer. Cost: it is a simulation and cannot react to events.

**17. Stateless MCP with JSON responses.** Works through any proxy and survives restarts. Cost: no server-initiated
messages, which none of the eight tools need.

**18. One restaurant per cart.** One order is one kitchen and one rider.

**19. Preference memory is computed from past orders, not stored.** It cannot go stale, there is nothing extra to protect,
and it can be switched off. It adds 0.3 stars to familiar cuisines when ranking and never filters.

**20. Vercel, with every bit of shared state in PostgreSQL.** The free plan has no 15-minute sleep and runs FastAPI directly.
In return, instances come and go, so nothing may live in memory: the login throttle and the "still answering" lock moved
from Python variables to tables. Cost: two small writes. Gain: correct with any number of instances.

**21. Speech runs in the browser.** The Web Speech API needs no key, no upload endpoint and no extra cost, and a spoken yes
passes the same check as a typed one. Cost: it works in Chrome, Edge and Safari only, and Chrome sends the audio to Google to
transcribe it. The app says that voice is handled by the browser.

**22. Dishes are drawn, not photographed.** The dataset has no pictures. Stock photos would show food the restaurant does not
sell, and hotlinks break. Each drawing is worked out from the dish's name, so it weighs nothing and always loads.

**23. No group orders.** A shared cart needs an answer to "whose allergies apply?". The safe answers are either very strict or
need a cart per person, and a rushed version would weaken the one guarantee that matters here.

**24. Code reads what the model wrote before it stands.** Prices next to a dish are compared with what the tools returned, and an
answer that stops mid-sentence is noticed. The model gets one chance to correct it, then the rules engine answers. Cost: the
user may see text disappear and come back, and a rare false alarm costs one more model call. It covers prices, not every claim: a
wrong rating or delivery time in the text would pass, which is why the cards and the cart always show the real ones.
