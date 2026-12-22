// Classic script. The script host also serves checkout and scoped summaries.
(() => {
  const origin = new URL(document.currentScript.src).origin;
  if (customElements.get("pawimpact-campaign")) return;
  customElements.define(
    "pawimpact-campaign",
    class extends HTMLElement {
      static observedAttributes = ["campaign-id", "theme", "currency"];
      constructor() {
        super();
        this.attachShadow({ mode: "open" });
      }
      connectedCallback() {
        this.render();
      }
      disconnectedCallback() {
        this.request?.abort();
      }
      attributeChangedCallback() {
        if (this.isConnected) this.render();
      }
      async render() {
        this.request?.abort();
        const request = (this.request = new AbortController());
        const id = this.getAttribute("campaign-id"),
          root = this.shadowRoot;
        root.textContent = "Loading PawImpact…";
        try {
          if (
            !/^[0-9a-f-]{36}$/i.test(id) ||
            (this.getAttribute("currency") || "MYR") !== "MYR"
          )
            throw Error();
          const response = await fetch(origin + "/v1/widget/" + id, {
            credentials: "omit",
            signal: request.signal,
            referrerPolicy: "no-referrer",
            cache: "no-store",
          });
          if (!response.ok) throw Error();
          const data = await response.json();
          if (request.signal.aborted) return;
          root.textContent = "";
          const add = (tag, value) => {
            const el = document.createElement(tag);
            el.textContent = value;
            root.append(el);
            return el;
          };
          add(
            "style",
            `:host{display:block;max-width:410px;padding:22px;color:#17392c;background:#eff5ec;border-radius:20px;font:16px/1.5 system-ui}:host([theme=dark]){background:#153629;color:white}progress{width:100%;accent-color:#377e59}a,button{display:inline-block;background:#20573f;color:white;border:1px solid #9cc9a5;padding:12px;border-radius:12px;margin:5px;cursor:pointer}`,
          );
          add("small", "PawImpact · Simulation only");
          add("h2", data.animal);
          const bar = add("progress", "");
          bar.max = data.goal;
          bar.value = data.raised;
          bar.setAttribute("aria-label", "Confirmed funding");
          const money = (n) => "RM " + (n / 100).toFixed(2);
          add("p", money(data.raised) + " of " + money(data.goal));
          add(
            "p",
            data.ratio
              ? "Potential " +
                  data.ratio / 100 +
                  "% match, subject to caps and availability."
              : "No active matching offer.",
          );
          if (data.status === "published") {
            const link = add("a", "Review simulated gift");
            link.href = origin + "/#share=" + id;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.onclick = () => this.signal("checkout");
          } else add("p", data.status);
          add("button", "Refresh").onclick = () => this.render();
          this.signal("view");
        } catch {
          if (!request.signal.aborted)
            root.textContent = "PawImpact campaign unavailable.";
        }
      }
      signal(action) {
        this.dispatchEvent(
          new CustomEvent("pawimpact", { detail: { action }, bubbles: true }),
        );
      }
    },
  );
})();
