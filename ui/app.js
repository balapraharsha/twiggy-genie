const $ = (id) => document.getElementById(id),
  el = (tag, text, cls = "") => {
    let x = document.createElement(tag);
    x.textContent = text;
    x.className = cls;
    return x;
  },
  btn = (text, fn) => {
    let b = el("button", text);
    b.onclick = fn;
    return b;
  };
let token = sessionStorage.token,
  mode,
  user,
  busy = false;
let invite = location.hash.startsWith("#join=")
  ? location.hash.slice(6)
  : sessionStorage.invite;
if (invite) {
  sessionStorage.invite = invite;
  history.replaceState(null, "", location.pathname);
  $("landing").prepend(
    el(
      "p",
      "You have a group invitation. Sign in and review your own cart before sharing.",
    ),
  );
}
async function groupAction(action, confirmation = "") {
  const area = $("groupInfo");
  try {
    const r = await api("group", {
      action,
      invite: invite || "",
      confirmation,
    });
    if (r.invite) sessionStorage.invite = invite = r.invite;
    if (r.closed || r.order_id || action === "withdraw") {
      sessionStorage.removeItem("invite");
      invite = "";
      area.replaceChildren(
        el(
          "p",
          r.order_id
            ? "Group order placed. Track it below."
            : r.closed
              ? "Invite closed."
              : "Cart withdrawn.",
        ),
      );
      await refresh();
      if (r.order_id) go("orders");
      return;
    }
    area.replaceChildren();
    if (r.confirmation) {
      for (const line of r.items)
        area.append(
          el(
            "p",
            (line.diner || "Diner") +
              " · " +
              line.quantity +
              " × " +
              line.name +
              " · ₹" +
              line.quantity * line.price,
          ),
        );
      area.append(
        el("b", "Combined total ₹" + r.total),
        btn(
          r.level === 2
            ? "Approve high value"
            : action === "approve"
              ? "Confirm again"
              : "Confirm group order",
          () => groupAction("approve", r.confirmation),
        ),
        btn("Back without ordering", () => groupAction("status")),
      );
      return;
    }
    if (action === "join") {
      area.append(
        el("p", "Cart shared. Re-share after any changes."),
        btn("Withdraw cart", () => groupAction("withdraw")),
      );
      return;
    }
    area.append(
      el(
        "p",
        r.guests +
          " shared carts · " +
          (r.expires
            ? "Expires " + new Date(r.expires * 1000).toLocaleTimeString()
            : "30-minute invitation"),
      ),
    );
    if (r.host) {
      const link = el("input", "");
      link.readOnly = true;
      link.value = location.origin + "/#join=" + invite;
      link.setAttribute("aria-label", "Invitation link");
      area.append(
        link,
        btn("Copy invite", async () => {
          try {
            await navigator.clipboard.writeText(link.value);
            $("notice").textContent = "Invitation copied";
          } catch {
            link.select();
            $("notice").textContent = "Select and copy the invite link";
          }
        }),
        btn("Review group", () => groupAction("review")),
        btn("Close invite", () => groupAction("close")),
      );
    } else {
      area.append(
        el(
          "p",
          "Share all current items with the host and authorize them to order these portions for you. Your profile stays private.",
        ),
        btn("Share my cart", () => groupAction("join")),
      );
      if (r.joined)
        area.append(btn("Withdraw cart", () => groupAction("withdraw")));
    }
  } catch (e) {
    area.replaceChildren(
      el("p", e.message),
      btn("Refresh group", () => groupAction("status")),
      btn("Dismiss link", () => {
        invite = "";
        sessionStorage.removeItem("invite");
        area.replaceChildren();
      }),
    );
  }
}
function readReply(text) {
  if (!("speechSynthesis" in window) || !window.SpeechSynthesisUtterance) {
    $("notice").textContent =
      "Read-aloud is unavailable. You can still read the reply.";
    return;
  }
  speechSynthesis.cancel();
  const line = new SpeechSynthesisUtterance(text);
  line.lang = $("lang").value;
  line.onerror = () => {
    $("notice").textContent = "Voice unavailable. The reply is shown in chat.";
  };
  speechSynthesis.speak(line);
}
function logout() {
  sessionStorage.clear();
  location.reload();
}
async function api(path, body, method = body ? "POST" : "GET") {
  let res = await fetch("/api/" + path, {
    signal: path === "stream" ? controller.signal : undefined,
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token,
    },
    body: JSON.stringify(body),
  });
  if (path === "stream" && res.ok) return res;
  if (res.status === 429)
    throw Error("Genie is busy. Please try again shortly.");
  let v = await res.json();
  if (!res.ok || v.ok === false)
    throw Error(v.detail || v.error || "Request failed");
  return v.data || v;
}
function access(m) {
  mode = m;
  $("heading").textContent = {
    me: "Your profile",
    login: "Sign in",
    signup: "Create account",
  }[m];
  for (let id of ["credentials", "profileFields"]) {
    let hide = id === "credentials" ? m === "me" : m === "login";
    $(id).hidden = hide;
    $(id)
      .querySelectorAll("input,select")
      .forEach((x) => (x.disabled = hide));
  }
  $("password").autocomplete =
    m === "login" ? "current-password" : "new-password";
  $("error").textContent = "";
  $("modal").showModal();
}
function edit() {
  for (let k of ["address", "city", "budget", "diet", "allergens"])
    $(k).value = user.profile[k];
  $("person").value = user.profile.name;
  access("me");
}
$("authForm").onsubmit = async (e) => {
  e.preventDefault();
  if (mode !== "login" && !$("city").value) return;
  let profile = {
    name: $("person").value,
    address: $("address").value,
    city: $("city").value,
    diet: $("diet").value,
    budget: +$("budget").value,
    allergens: $("allergens")
      .value.split(",")
      .map((x) => x.trim())
      .filter(Boolean),
  };
  try {
    if (mode === "me") await api("me", profile, "PUT");
    else
      token = sessionStorage.token = (
        await api(mode, {
          email: $("email").value,
          password: $("password").value,
          ...(mode === "signup" ? { profile } : {}),
        })
      ).token;
    if (mode !== "login")
      localStorage.lang = $("lang").value = $("signupLang").value;
    $("password").value = "";
    $("modal").close();
    closePanels();
    await refresh(true);
    if (initialPrompt) {
      const q = initialPrompt;
      initialPrompt = "";
      send(q);
    }
  } catch (e) {
    $("error").textContent = e.message;
  }
};
const tool = (name, args = {}) => api("tools/" + name, args);
function show(x) {
  $("feed").append(el("p", x.user, "bubble"), el("p", x.reply));
}
async function refresh(reset = false) {
  user = await api("me");
  $("account").hidden = $("workspace").hidden = false;
  $("landing").hidden = true;
  $("where").textContent =
    user.profile.city +
    "  /  " +
    user.profile.diet +
    "  /  ₹" +
    user.cart.budget +
    " limit";
  $("history").replaceChildren();
  if (reset) {
    $("quick").hidden = !!user.history.length;
    $("feed").replaceChildren();
    user.history.slice(-4).forEach(show);
  }
  for (let x of user.history.slice().reverse())
    $("history").append(
      btn(x.user, () => {
        go("genie");
        $("quick").hidden = true;
        $("trace").replaceChildren();
        $("feed").replaceChildren();
        show(x);
      }),
    );
  drawState();
  let c = $("cart");
  c.replaceChildren();
  if (!user.cart.items.length)
    c.append(
      empty(
        "cart",
        "Your cart is empty",
        "Choose a dish in Genie or Discover to get started.",
      ),
      btn("Explore dishes", () => go("discover")),
    );
  for (let d of user.cart.items) {
    let row = el("div", "", "row");
    c.append(
      el("b", d.name),
      el(
        "small",
        user.details[d.id].restaurant +
          " · ~" +
          user.details[d.id].eta +
          " min",
      ),
      el(
        "small",
        d.veg_type +
          " · Declared allergens: " +
          (d.allergens.join(", ") || "none listed"),
      ),
      row,
    );
    row.append(
      btn("−", () => change(d.id, d.quantity - 1)),
      el("span", d.quantity),
      btn("+", () => change(d.id, d.quantity + 1)),
      el("strong", "₹" + d.price * d.quantity),
    );
    row
      .querySelector("button")
      .setAttribute("aria-label", "Decrease " + d.name);
    row
      .querySelectorAll("button")[1]
      .setAttribute("aria-label", "Increase " + d.name);
    if (d.blocked) c.append(el("small", d.blocked, "error"));
    if (user.cart.items.length === 1)
      c.append(
        btn("Swap for a cheaper dish", () =>
          send("Replace with a cheaper dish"),
        ),
      );
  }
  if (user.cart.items.length) totals(c);
  if (invite && reset) {
    go("group");
  }
  await track();
}
let watcher, retryTimer, failures = 0, orderSnapshot = {}, readSequence = 0;
function watchOrders() {
  if (watcher || retryTimer || document.hidden || !token) return;
  if (!Object.values(orderSnapshot).some(s => !["DELIVERED", "CANCELLED"].includes(s))) return;
  const active = new AbortController();
  watcher = active;
  const timeout = setTimeout(() => active.abort(), 60000);
  (async () => {
    let terminal = false;
    try {
      const response = await fetch("/api/order-events", {
        headers: { Authorization: "Bearer " + token },
        signal: active.signal,
      });
      if (response.status === 401) {
        terminal = true;
        $("notice").textContent = "Sign in again for delivery updates.";
        return;
      }
      if (!response.ok) throw Error("Status stream unavailable");
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      while (watcher === active) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += value;
        const frames = buffer.split("\n\n");
        buffer = frames.pop();
        for (const frame of frames) {
          if (!frame.startsWith("data: ")) continue;
          const event = JSON.parse(frame.slice(6));
          const changes = Object.entries(event.states).filter(([id, state]) =>
            orderSnapshot[id] !== state);
          if (changes.length) {
            await track();
            for (const [id, state] of changes) {
              if (orderSnapshot[id] === state)
                $("feed").append(message("Order " + id.slice(-6) + " · " + state.replaceAll("_", " ")));
            }
          }
          failures = 0;
          if (event.terminal) {
            terminal = true;
            return;
          }
        }
      }
    } catch {
      failures++;
    } finally {
      clearTimeout(timeout);
      active.abort();
      if (watcher !== active) return;
      watcher = null;
      if (!terminal && !document.hidden) {
        retryTimer = setTimeout(async () => {
          try {
            if (failures) await track();
          } catch {
            $("notice").textContent = "Retrying delivery updates…";
          } finally {
            retryTimer = null;
            watchOrders();
          }
        }, failures ? Math.min(10000, 1000 * 2 ** failures) : 1000);
      }
    }
  })();
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    watcher?.abort();
    watcher = null;
    clearTimeout(retryTimer);
    retryTimer = null;
  } else if (token) track().catch(fail);
});
async function track() {
  if (!token) return;
  const sequence = ++readSequence;
  let r = await tool("orders");
  if (sequence !== readSequence) return;
  orderSnapshot = Object.fromEntries(r.orders.map(x => [x.order_id, x.status]));
  watchOrders();
  const expanded = new Set(
    [...$("live").querySelectorAll("details[open]")].map(
      (d) => d.dataset.order,
    ),
  );
  $("live").replaceChildren();
  const latest = r.orders[0];
  $("chatStatus").textContent = latest
    ? "Latest order · " +
      latest.status.replaceAll("_", " ") +
      " · ₹" +
      latest.total
    : "";
  for (let x of r.orders.slice(0, 5)) {
    let d = el("details", "");
    d.append(
      el("summary", x.status.replaceAll("_", " ") + " · ₹" + x.total),
      el("small", x.items.map((i) => i.quantity + " × " + i.name).join(", ")),
    );
    d.append(
      el("small", "Order " + x.order_id),
      el("small", (x.restaurants || []).join(", ")),
    );
    d.dataset.order = x.order_id;
    d.open = expanded.has(x.order_id);
    const stages = [
      "PLACED",
      "ACCEPTED",
      "PREPARING",
      "OUT_FOR_DELIVERY",
      "DELIVERED",
    ];
    if (stages.includes(x.status)) {
      let meter = document.createElement("progress");
      meter.max = 5;
      meter.value = stages.indexOf(x.status) + 1;
      meter.setAttribute("aria-label", "Delivery progress");
      const timeline = el("ol", "");
      for (let stage of stages)
        timeline.append(
          el(
            "li",
            stage.replaceAll("_", " "),
            stages.indexOf(stage) <= stages.indexOf(x.status) ? "reached" : "",
          ),
        );
      d.append(timeline, meter);
    }
    $("live").append(d);
    if (["PLACED", "ACCEPTED"].includes(x.status))
      d.append(
        btn("Cancel order", async () => {
          try {
            await tool("cancel_order", { order_id: x.order_id });
            await track();
          } catch (e) {
            $("notice").textContent = e.message;
          }
        }),
      );
  }
  if (!r.orders.length)
    $("live").append(
      empty(
        "meal",
        "No orders yet",
        "Your confirmed orders and delivery updates will appear here.",
      ),
      btn("Discover food", () => go("discover")),
    );
}
function stale() {
  document.querySelectorAll("#feed button").forEach((b) => {
    if (b.textContent.startsWith("Confirm")) b.disabled = true;
  });
}
async function change(id, n) {
  stale();
  try {
    await tool("update_cart", {
      dish_id: id,
      quantity: n,
      expected_version: user.cart.version,
    });
    await refresh();
    $("notice").textContent = "Cart updated. Review before confirming.";
  } catch (e) {
    $("notice").textContent = e.message;
  }
}
$("compose").onsubmit = (e) => {
  e.preventDefault();
  send($("promptBox").value);
};
async function send(text, review = null) {
  if (busy || !text.trim()) return;
  go("genie");
  controller = new AbortController();
  $("stop").hidden = false;
  $("notice").classList.add("busy");
  autoScroll = true;
  busy = true;
  $("quick").hidden = true;
  document.querySelector("#compose .hot").disabled = true;
  $("promptBox").value = "";
  $("notice").textContent = "Checking your request…";
  $("trace").replaceChildren();
  let feed = $("feed");
  feed.querySelectorAll("button").forEach((b) => (b.disabled = true));
  feed.append(el("p", text, "bubble"));
  $("scroll").scrollTop = $("scroll").scrollHeight;
  const draft = el("p", "", "answer");
  try {
    let reader = (await api("stream", { text, review })).body
        .pipeThrough(new TextDecoderStream())
        .getReader(),
      buffer = "",
      answer;
    while (true) {
      let { done, value } = await reader.read();
      if (done) break;
      buffer += value;
      let parts = buffer.split("\n\n");
      buffer = parts.pop();
      for (let part of parts) {
        let v = JSON.parse(part.slice(6));
        if (v.delta) {
          if (!draft.isConnected) feed.append(draft);
          draft.append(document.createTextNode(v.delta));
        } else if (v.final) answer = v.final;
        else {
          let d = el("details", "");
          d.append(
            el(
              "summary",
              v.event.tool +
                " · " +
                (v.event.transport || "") +
                " · " +
                v.event.ms +
                " ms · " +
                v.event.result,
            ),
            el(
              "pre",
              JSON.stringify(
                {
                  inputs: v.event.inputs,
                  outcome: v.event.response,
                  sample: v.event.dish_ids,
                },
                null,
                2,
              ),
            ),
          );
          $("trace").append(d);
          $("notice").textContent =
            v.event.result === "blocked"
              ? "Checking a restriction…"
              : {
                  search_restaurants: "Reviewing available dishes…",
                  add_to_cart: "Cart updated. Preparing your review…",
                  preview_order: "Review ready…",
                }[v.event.tool] || "Processing the result…";
          if (autoScroll) $("scroll").scrollTop = $("scroll").scrollHeight;
        }
      }
    }
    if (!answer) throw Error("Interrupted. Check orders before retrying.");
    $("notice").textContent = "";
    await refresh();
    $("trace").prepend(
      el(
        "small",
        answer.planner === "model"
          ? "AI planner · " + answer.model
          : answer.planner === "fallback"
            ? "Local rules · model unavailable"
            : "Direct action",
      ),
    );
    draft.remove();
    if (!answer.kind.startsWith("confirm"))
      feed.append(message(answer.message));
    if (answer.kind === "blocked") {
      feed.append(btn("Review preferences", () => go("settings")));
      if (
        answer.trace.every((x) =>
          ["get_menu", "search_restaurants", "view_cart"].includes(x.tool),
        ) &&
        answer.trace.length
      )
        feed.append(btn("Browse open menus", () => go("discover")));
    }
    if (answer.kind === "placed") {
      feed.append(tag("done", "Order confirmed"));
      go("orders");
    }
    if (answer.cards.length) {
      const list = el("div", "", "cards");
      for (let d of answer.kind === "confirm"
        ? answer.cards.slice(0, 1)
        : answer.cards)
        list.append(dishCard(d, answer.kind === "confirm"));
      feed.append(list);
    }
    if (answer.kind.startsWith("confirm")) {
      feed.append(message(answer.message));
      reviewOrder(answer);
    }
    feed.append(
      el(
        "small",
        new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      ),
    );
    feed.append(
      btn("Copy reply", async () => {
        try {
          await navigator.clipboard.writeText(answer.message);
          $("notice").textContent = "Copied reply.";
        } catch {
          $("notice").textContent = "Select the reply to copy it.";
        }
      }),
    );
    if (answer.provider?.status === "quota")
      $("notice").textContent =
        "Model limit reached. Local ordering rules are active.";
    if (answer.kind === "recommend" && answer.cards.length > 1)
      feed.append(
        btn("Compare prices", () => send("Compare these by price")),
        btn("Different options", () => send("Something else")),
      );
    if ("speechSynthesis" in window)
      feed.append(
        btn("Read aloud", () => readReply(answer.message)),
        btn("Stop speech", () => speechSynthesis.cancel()),
      );
    if (autoScroll) $("scroll").scrollTop = $("scroll").scrollHeight;
  } catch (e) {
    $("notice").textContent =
      e.name === "AbortError"
        ? "Stopped listening for a response. Check your cart and orders before resending."
        : e.message;
    feed.append(btn("Refresh cart and orders", () => refresh().catch(fail)));
    await refresh().catch(fail);
  } finally {
    draft.remove();
    $("notice").classList.remove("busy");
    $("stop").hidden = true;
    busy = false;
    document.querySelector("#compose .hot").disabled = false;
  }
}
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (Recognition) {
  const mic = $("voice"),
    speech = new Recognition();
  speech.lang = "en-IN";
  mic.hidden = false;
  mic.onclick = () => {
    if (mic.dataset.active === "true") {
      speech.stop();
      return;
    }
    try {
      speech.lang = $("lang").value;
      speech.start();
      mic.dataset.active = "true";
      mic.replaceChildren(icon("stop"));
      mic.setAttribute("aria-label", "Stop dictation");
    } catch {
      $("notice").textContent = "Microphone busy. Please type instead.";
    }
  };
  speech.onresult = (e) => {
    $("promptBox").value = e.results[0][0].transcript;
    $("promptBox").focus();
  };
  speech.onerror = () => {
    $("notice").textContent =
      "Voice input unavailable. Type your request instead.";
  };
  speech.onend = () => {
    mic.dataset.active = "false";
    mic.replaceChildren(icon("voice"));
    mic.setAttribute("aria-label", "Dictate request");
  };
}
fetch("/availability")
  .then((r) => r.json())
  .then((counts) => {
    const city = $("city");
    for (const [name, count] of Object.entries(counts))
      city.add(new Option(name + " · " + count + " open", name));
    if (user?.profile) city.value = user.profile.city;
    else if (!counts[city.value])
      city.value = Object.keys(counts).find((c) => counts[c]) || city.value;
  })
  .catch(() =>
    api("cities").then((c) =>
      c.forEach((x) => $("city").add(new Option(x, x))),
    ),
  );
bind();
if (token)
  refresh(true).catch(() => {
    sessionStorage.clear();
  });
