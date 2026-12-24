import { useState, type ReactNode } from "react";
import { ConnectAssistant } from "../components/ConnectAssistant";
import { ProfileFields } from "../components/ProfileFields";
import { api } from "../lib/api";
import { useTwiggy } from "../lib/app";
import { Field, Form } from "../ui/Form";
import { Page } from "./Page";

export function AccountPage() {
  const { token, me, cart, genie, notify, refreshMe, signOut } = useTwiggy();
  const [profile, setProfile] = useState(me.profile);

  const save = async () => {
    await api(token, "PUT", "/me/profile", profile);
    genie.withdrawPreview(); // the address or the rules may have changed since that preview
    await Promise.all([refreshMe(), cart.reload()]);
    notify("Preferences saved");
  };
  const keep = async (form: FormData) => {
    await api(token, "POST", "/me/account", Object.fromEntries(form));
    await refreshMe();
    notify("Account created. Your cart and orders are kept");
  };

  return (
    <Page
      title={me.email ? me.name : "Your account"}
      action={
        <button className="btn-quiet" onClick={signOut}>
          Log out
        </button>
      }
    >
      <div className="grid items-start gap-5 2xl:grid-cols-2">
        <Section title="Food and delivery" note="Genie, the cart and every connected assistant follow these.">
          <Form submit="Save preferences" onSubmit={save}>
            <ProfileFields profile={profile} onChange={(change) => setProfile((p) => ({ ...p, ...change }))} />
          </Form>
        </Section>
        <div className="grid gap-5">
          {!me.email && (
            <Section title="Keep this account" note="You are a guest. Add an email to log in again from any device.">
              <Form submit="Create account" onSubmit={keep}>
                <Field label="Name" name="name" required maxLength={120} autoComplete="name" />
                <Field label="Email" name="email" type="email" required autoComplete="email" />
                <Field label="Password" hint="At least 8 characters" name="password" type="password" required minLength={8} autoComplete="new-password" />
              </Form>
            </Section>
          )}
          <Section title="Use Twiggy from another assistant">
            <ConnectAssistant />
          </Section>
        </div>
      </div>
    </Page>
  );
}

function Section({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <section className="card p-5">
      <h2 className="text-xl font-bold">{title}</h2>
      {note && <p className="text-muted">{note}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}
