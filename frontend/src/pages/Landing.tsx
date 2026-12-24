import { ArrowRight, Check, SendHorizontal } from "lucide-react";
import { useState, type FormEvent } from "react";
import { DishArt } from "../art/DishArt";
import { ProfileFields, NEW_PROFILE } from "../components/ProfileFields";
import { api } from "../lib/api";
import { Field, Form } from "../ui/Form";
import { Logo, VegMark } from "../ui/Marks";
import { Sheet } from "../ui/Sheet";

type Door = "guest" | "signup" | "login";
const EXAMPLES = ["Something spicy under ₹300, no peanuts", "Biryani for two in 40 minutes", "300 ke andar kuch mild"];

/** The start page. A visitor can type a request at once; Genie asks only for what it needs to keep them safe. */
export function Landing({ onSignIn }: { onSignIn: (token: string, firstWords?: string) => void }) {
  const [door, setDoor] = useState<Door | null>(null);
  const [words, setWords] = useState("");
  const [profile, setProfile] = useState(NEW_PROFILE);
  const change = (part: Partial<typeof profile>) => setProfile((p) => ({ ...p, ...part }));

  const enter = async (path: string, body: object) =>
    onSignIn((await api<{ token: string }>(null, "POST", path, body)).token, words.trim());
  const ask = (event: FormEvent) => {
    event.preventDefault();
    setDoor("guest");
  };

  return (
    <div className="bg-paper min-h-full">
      <div className="bg-brinjal-deep relative overflow-hidden text-white">
        <header className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
          <Logo light />
          <div className="flex gap-2">
            <button className="rounded-xl px-3.5 py-2 font-semibold hover:bg-white/10" onClick={() => setDoor("login")}>
              Log in
            </button>
            <button className="text-brinjal-deep hidden rounded-xl bg-white px-4 py-2 font-semibold hover:bg-white/90 sm:block" onClick={() => setDoor("signup")}>
              Create account
            </button>
          </div>
        </header>
        <div className="relative z-10 mx-auto max-w-6xl px-5 pt-10 pb-64 sm:pt-16 lg:pt-20 lg:pb-32">
          <div className="lg:max-w-[36rem]">
            <h1 className="text-[2.75rem] leading-[1.05] font-bold tracking-tight sm:text-6xl">Food delivery you can talk to</h1>
            <p className="mt-5 max-w-lg text-lg text-white/80 sm:text-xl">
              Tell Genie what you want, your budget and what you can’t eat. It finds the dish, fills your cart and waits for
              your yes.
            </p>
            <form onSubmit={ask} className="text-ink mt-8 flex items-center rounded-2xl bg-white p-1.5 pl-5">
              <input
                className="h-12 min-w-0 flex-1 bg-transparent text-lg outline-none"
                aria-label="What do you feel like eating?"
                placeholder="What do you feel like eating?"
                maxLength={1000}
                value={words}
                onChange={(e) => setWords(e.target.value)}
              />
              <button className="btn h-12 px-5" aria-label="Ask Genie">
                <span className="hidden sm:inline">Ask Genie</span>
                <SendHorizontal size={19} aria-hidden="true" />
              </button>
            </form>
            <ul className="mt-4 flex flex-wrap gap-2">
              {EXAMPLES.map((text) => (
                <li key={text}>
                  <button
                    className="rounded-full border border-white/25 px-3.5 py-1.5 text-white/90 hover:border-white hover:bg-white/10"
                    onClick={() => {
                      setWords(text);
                      setDoor("guest");
                    }}
                  >
                    {text}
                  </button>
                </li>
              ))}
            </ul>
            <p className="mt-5 text-white/70">No sign-up needed. This is a demo: no real food or money is involved.</p>
          </div>
        </div>
        <Table />
      </div>

      <section className="mx-auto grid max-w-6xl gap-10 px-5 py-16 lg:grid-cols-2 lg:items-center lg:gap-16 lg:py-24">
        <div>
          <h2 className="text-4xl leading-tight font-bold">You see every step, and nothing happens without you</h2>
          <dl className="mt-8 grid gap-6 text-lg">
            <Point title="It hears your limits">
              Budget, time, spice, diet and allergies are read from your words and shown above the message box, so you can
              correct them.
            </Point>
            <Point title="It shows its work">Each answer lists the real tool calls behind it, with timing, input and output.</Point>
            <Point title="It waits for your yes">
              You always see dishes, total and delivery time first. Orders above ₹2,000 need two confirmations.
            </Point>
          </dl>
        </div>
        <Exchange />
      </section>

      <section className="bg-page">
        <div className="mx-auto max-w-6xl px-5 py-16 lg:py-24">
          <h2 className="max-w-2xl text-4xl leading-tight font-bold">The rules live in code, so no prompt can bend them</h2>
          <dl className="mt-10 grid gap-x-16 gap-y-8 text-lg sm:grid-cols-2">
            <Point title="Diet and allergies">
              A dish that breaks your profile can’t enter your cart, whoever asks for it. Labels come from restaurants, so
              cross-contamination is never ruled out.
            </Point>
            <Point title="Budget">Your limit covers the whole order, not just one dish, and it is checked again when you order.</Point>
            <Point title="One yes, one order">Each confirmation works once, for ten minutes, for exactly the cart you saw.</Point>
            <Point title="Hidden instructions">
              Some restaurant descriptions in our data try to trick assistants. Genie never gets to read them.
            </Point>
          </dl>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl gap-10 px-5 py-16 lg:grid-cols-2 lg:gap-16 lg:py-24">
        <div>
          <h2 className="text-4xl leading-tight font-bold">Order from Claude, Cursor or any MCP assistant</h2>
          <p className="text-muted mt-5 text-lg">
            Twiggy’s search, cart and orders are eight MCP tools. Genie uses the same ones, so your limits hold wherever you
            order from.
          </p>
          <button className="btn mt-7 px-5 py-3" onClick={() => setDoor("guest")}>
            Get started <ArrowRight size={18} aria-hidden="true" />
          </button>
        </div>
        <pre className="bg-brinjal-deep self-start overflow-x-auto rounded-2xl p-5 text-sm leading-relaxed text-white/90">
          {`claude mcp add --transport http twiggy \\
  ${location.origin}/mcp \\
  --header "Authorization: Bearer <your token>"

> order a masala dosa under ₹300

search_restaurants   get_menu       add_to_cart
view_cart            preview_order  place_order
track_order          cancel_order`}
        </pre>
      </section>

      <footer className="border-line border-t">
        <p className="text-muted mx-auto max-w-6xl px-5 py-8">
          Twiggy is a fictional delivery service, built for India AI Open 2026. Restaurants, dishes and deliveries are simulated.{" "}
          <a className="link" href="https://github.com/Sakethram14/twiggy-genie">
            Source code
          </a>
        </p>
      </footer>

      {door === "guest" && (
        <Sheet title="Before Genie starts" onClose={() => setDoor(null)}>
          {words.trim() && <p className="bg-brinjal mb-5 w-fit rounded-2xl rounded-bl-md px-4 py-2.5 text-white">{words.trim()}</p>}
          <Form submit={words.trim() ? "Ask Genie" : "Start"} onSubmit={() => enter("/eval/token", profile)}>
            <ProfileFields brief profile={profile} onChange={change} />
          </Form>
        </Sheet>
      )}
      {door === "signup" && (
        <Sheet title="Create account" onClose={() => setDoor(null)}>
          <Form submit="Create account" onSubmit={(form) => enter("/auth/signup", { ...profile, ...account(form) })}>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Name" name="name" required maxLength={120} autoComplete="name" />
              <Field label="Email" name="email" type="email" required autoComplete="email" />
              <div className="sm:col-span-2">
                <Field label="Password" hint="At least 8 characters" name="password" type="password" required minLength={8} autoComplete="new-password" />
              </div>
            </div>
            <ProfileFields profile={profile} onChange={change} />
          </Form>
          <Switch text="Already have an account?" action="Log in" onClick={() => setDoor("login")} />
        </Sheet>
      )}
      {door === "login" && (
        <Sheet title="Log in" onClose={() => setDoor(null)}>
          <Form submit="Log in" onSubmit={(form) => enter("/auth/login", Object.fromEntries(form))}>
            <Field label="Email" name="email" type="email" required autoComplete="email" />
            <Field label="Password" name="password" type="password" required autoComplete="current-password" />
          </Form>
          <Switch text="New to Twiggy?" action="Create an account" onClick={() => setDoor("signup")} />
        </Sheet>
      )}
    </div>
  );
}

const account = (form: FormData) => ({ name: form.get("name"), email: form.get("email"), password: form.get("password") });

const Switch = ({ text, action, onClick }: { text: string; action: string; onClick: () => void }) => (
  <p className="mt-5 text-center">
    {text}{" "}
    <button className="link" onClick={onClick}>
      {action}
    </button>
  </p>
);

const Point = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <div>
    <dt className="font-bold">{title}</dt>
    <dd className="text-muted">{children}</dd>
  </div>
);

/** A laid table seen from above, running off the edge of the page. */
const Table = () => (
  <div
    aria-hidden="true"
    className="absolute bottom-0 left-1/2 h-60 w-[44rem] -translate-x-1/2 lg:inset-y-0 lg:right-0 lg:left-auto lg:h-auto lg:w-[46%] lg:translate-x-0"
  >
    {(
      [
        ["Veg Thali", "left-[2%] top-[22%] size-60 lg:left-[20%] lg:top-[34%] lg:size-[23rem]"],
        ["Mysore Masala Dosa", "left-[33%] top-[4%] size-56 lg:left-[4%] lg:top-[5%] lg:size-60"],
        ["Hyderabadi Chicken Biryani", "left-[62%] top-[20%] size-60 lg:left-[56%] lg:top-[11%] lg:size-64"],
        ["Pani Puri", "hidden lg:block lg:left-[-9%] lg:top-[58%] lg:size-56"],
        ["Paneer Butter Masala", "hidden lg:block lg:left-[73%] lg:top-[56%] lg:size-72"],
        ["Gulab Jamun", "hidden lg:block lg:left-[90%] lg:top-[24%] lg:size-52"],
      ] as const
    ).map(([name, place]) => (
      <DishArt key={name} name={name} className={`absolute drop-shadow-2xl ${place}`} />
    ))}
  </div>
);

/** A real exchange with the app, drawn still. */
function Exchange() {
  return (
    <figure className="bg-page border-line rounded-3xl border p-4 sm:p-6">
      <figcaption className="sr-only">An example conversation with Genie</figcaption>
      <p className="bg-brinjal ml-auto w-fit max-w-[85%] rounded-3xl rounded-br-md px-4 py-2.5 text-white">
        Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I’m vegetarian
      </p>
      <ul className="text-muted mt-5 grid gap-1">
        {["Searching restaurants", "Updating your cart", "Checking diet, allergens, budget and total"].map((step) => (
          <li key={step} className="flex items-center gap-2">
            <Check size={16} className="text-leaf" aria-hidden="true" /> {step}
          </li>
        ))}
      </ul>
      <p className="mt-4 text-[1.0625rem]">I picked Mysore Masala Dosa from Sweet Corner 85. Shall I place it?</p>
      <div className="border-turmeric bg-paper mt-4 max-w-sm overflow-hidden rounded-2xl border-2">
        <p className="bg-turmeric px-4 py-2 font-bold">Waiting for your yes</p>
        <div className="flex items-center gap-3 p-4">
          <DishArt name="Mysore Masala Dosa" className="size-16 shrink-0" />
          <div className="flex-1 leading-snug">
            <p className="flex items-center gap-1.5 font-semibold">
              <VegMark type="veg" /> Mysore Masala Dosa
            </p>
            <p className="text-muted">About 20 min</p>
          </div>
          <span className="figures text-lg font-bold">₹272</span>
        </div>
      </div>
    </figure>
  );
}
