import { useState } from "react";

export function Account({
  member,
  call,
  logout,
}: {
  member: string;
  call: (path: string, body: unknown) => Promise<any>;
  logout: () => Promise<void>;
}) {
  const [error, setError] = useState(""),
    [waiting, busy] = useState(false);
  async function authenticate(invite = "") {
    busy(true);
    setError("");
    try {
      if (!window.PublicKeyCredential?.parseCreationOptionsFromJSON)
        throw Error(
          "Use a current passkey-compatible browser with device verification.",
        );
      const { options, ceremony } = await call(
        "accounts/begin",
        invite ? { invite } : {},
      );
      const credential = invite
        ? await navigator.credentials.create({
            publicKey:
              PublicKeyCredential.parseCreationOptionsFromJSON(options),
          })
        : await navigator.credentials.get({
            publicKey: PublicKeyCredential.parseRequestOptionsFromJSON(options),
          });
      if (!(credential instanceof PublicKeyCredential))
        throw Error("Passkey cancelled.");
      const result = await call("accounts/finish", {
        ceremony,
        credential: credential.toJSON(),
      });
      sessionStorage.setItem("pilot", JSON.stringify(result));
      location.reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Sign-in failed.");
    } finally {
      busy(false);
    }
  }
  if (member)
    return (
      <section className="reports">
        <strong>Private pilot · {member}</strong>
        <p>One assigned role · One-hour session · Fictional data only</p>
        <button
          className="back"
          onClick={async () => {
            try {
              await logout();
            } catch {
              setError(
                "Server sign-out failed. Close this tab to clear local access.",
              );
            }
          }}
        >
          Sign out
        </button>
        {error && <p role="alert">{error}</p>}
      </section>
    );
  return (
    <details className="reports">
      <summary>Private pilot access</summary>
      <p>
        Invited testers use one assigned role in a separate seven-day workspace.
        Passkeys require device verification.
      </p>
      <button disabled={waiting} onClick={() => authenticate()}>
        Sign in with a passkey
      </button>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void authenticate(
            String(new FormData(e.currentTarget).get("code")).trim(),
          );
        }}
      >
        <label>
          One-time invitation code
          <input
            name="code"
            autoComplete="off"
            type="password"
            required
            pattern="[A-Za-z0-9_\-]{43}"
          />
        </label>
        <button disabled={waiting}>Register passkey</button>
      </form>
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
