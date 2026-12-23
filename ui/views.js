let initialPrompt = "",
  controller,
  queryVersion = 0,
  autoScroll = true;
const smallScreen = () => matchMedia("(max-width:850px)").matches;
const drawer = () => matchMedia("(max-width:1120px)").matches;
function begin(q) {
  initialPrompt = q;
  access("signup");
}
function closePanels() {
  $("workspace").classList.remove("navOpen", "cartOpen");
}
function toggleCart(force) {
  let w = $("workspace");
  if (drawer()) {
    w.classList.remove("navOpen");
    w.classList.toggle("cartOpen", force ?? !w.classList.contains("cartOpen"));
  } else
    w.classList.toggle(
      "nocart",
      force === undefined ? !w.classList.contains("nocart") : !force,
    );
}
function go(key) {
  closePanels();
  document.querySelectorAll(".pane").forEach((x) => (x.hidden = x.id !== key));
  document.querySelectorAll("nav [data-page]").forEach((b) => {
    let chosen = b.dataset.page === key;
    b.classList.toggle("selected", chosen);
    if (chosen) {
      b.setAttribute("aria-current", "page");
      $("pageName").textContent = b.textContent;
    } else b.removeAttribute("aria-current");
  });
  if (key === "discover") discover();
  if (key === "orders") track().catch(fail);
  if (key === "group" && invite) groupAction("status");
}
function fail(e) {
  $("notice").textContent =
    e.message || "Connection interrupted. Check your cart before trying again.";
}
async function startChat() {
  if (busy) return;
  try {
    await api("new-chat", {});
    $("feed").replaceChildren();
    $("trace").replaceChildren();
    $("quick").hidden = false;
    $("notice").textContent =
      "New chat. Your cart and restrictions are unchanged.";
    go("genie");
    $("promptBox").focus();
  } catch (e) {
    fail(e);
  }
}
function joinLinkNow() {
  try {
    let x = new URL($("joinLink").value);
    if (x.origin !== location.origin || !x.hash.startsWith("#join="))
      throw Error();
    sessionStorage.invite = invite = x.hash.slice(6);
    $("joinLink").value = "";
    groupAction("status");
  } catch {
    $("groupInfo").textContent = "Use a complete Twiggy Genie invitation link.";
  }
}
function empty(symbol, title, desc) {
  let x = el("div", "", "empty"),
    image = el("img", "");
  image.src = "/ui/" + symbol + ".svg";
  image.alt = "";
  x.append(image, el("strong", title), el("p", desc));
  return x;
}
function tag(i, text) {
  let t = el("span", text, "tag");
  t.prepend(icon(i));
  return t;
}
function dishCard(d, selected = false) {
  let a = el("article", ""),
    pic = el("img", "");
  pic.src =
    "/ui/" +
    (d.cuisine === "Desserts"
      ? "dessert"
      : d.spice_level >= 4
        ? "spice"
        : d.veg_type === "veg"
          ? "veg"
          : "meal") +
    ".svg";
  pic.alt = "";
  let add = btn(selected ? "Add another" : "Add to cart", async () => {
    if (busy) return;
    add.disabled = true;
    try {
      stale();
      await tool("add_to_cart", {
        dish_id: d.id,
        expected_version: user.cart.version,
        request_id: crypto.randomUUID(),
      });
      await refresh();
      $("notice").textContent = "Added " + d.name + " to your cart.";
    } catch (e) {
      fail(e);
    } finally {
      add.disabled = false;
    }
  });
  add.prepend(icon("plus"));
  a.append(
    pic,
    el("small", d.restaurant + " · " + d.rating + "/5"),
    el("strong", d.name),
    el("b", "₹" + d.price + " · ~" + d.eta + " min"),
    tag("check", d.veg_type + " · Spice " + d.spice_level + "/5"),
    el(
      "small",
      "Declared allergens: " + (d.allergens.join(", ") || "none listed"),
    ),
    el(
      "small",
      "Open at search · Fits your diet and unit budget. Cross-contact unknown.",
    ),
    add,
  );
  return a;
}
async function discover() {
  let area = $("matches"),
    seq = ++queryVersion;
  area.replaceChildren(el("p", "Checking open restaurants…"));
  try {
    let filter = $("heat").value;
    let r = await tool("search_restaurants", {
      query: $("query").value.trim(),
      min_spice: filter === "hot" ? 4 : 1,
      max_spice: filter === "mild" ? 2 : 5,
    });
    if (seq !== queryVersion) return;
    area.replaceChildren(...r.matches.map((d) => dishCard(d)));
    if (!r.matches.length) {
      let x = empty(
        "search",
        r.open_count ? "No matching dishes" : "Kitchens are closed",
        r.open_count
          ? "Try another search or adjust the spice filter."
          : "Try again during local restaurant hours. You can still set preferences.",
      );
      x.append(btn("Preferences", () => go("settings")));
      area.append(x);
    }
  } catch (e) {
    area.replaceChildren(el("p", e.message), btn("Try again", discover));
  }
}
function drawState() {
  const p = user.active || user.profile,
    c = user.cart;
  $("where").replaceChildren(icon("pin"), document.createTextNode(p.city));
  $("count").textContent = c.items.reduce((n, d) => n + d.quantity, 0);
  $("basket").setAttribute(
    "aria-label",
    "Cart, " + $("count").textContent + " items",
  );
  $("limits").replaceChildren(
    tag("diet", p.diet),
    tag("budget", "₹" + p.budget + " limit"),
    tag(
      "shield",
      p.allergens.length
        ? "Avoid " + [...new Set(p.allergens)].join(", ")
        : "No exclusions set",
    ),
  );
  if (user.spice >= 4) $("limits").append(tag("spice", "Spicy search"));
  if (p.max_eta < 9999)
    $("limits").append(tag("delivery", "≤ " + p.max_eta + " min"));
  $("profileFacts").textContent = [
    p.city,
    p.diet,
    "₹" + p.budget,
    "Avoid " + (p.allergens.join(", ") || "nothing selected"),
  ].join(" · ");
  $("memory").textContent = user.memory ? "Disable memory" : "Enable memory";
  $("memory").onclick = () => send($("memory").textContent);
  $("review").disabled = !c.items.length;
  if (!$("history").childElementCount)
    $("history").append(el("small", "Your requests will appear here."));
}
function totals(parent) {
  let c = user.cart,
    remaining = c.budget - c.total,
    estimate = Math.max(
      0,
      ...Object.values(user.details || {}).map((x) => x.eta),
    );
  parent.append(
    el("p", "Subtotal ₹" + c.total + " · No fees"),
    el("h2", "Total ₹" + c.total),
  );
  let bar = el("progress", "");
  bar.max = c.budget || 1;
  bar.value = c.total;
  bar.setAttribute("aria-label", "Budget used");
  parent.append(
    bar,
    el(
      "p",
      remaining < 0
        ? "₹" + -remaining + " over budget"
        : "₹" + remaining + " remaining",
      remaining < 0 ? "error" : "",
    ),
  );
  if (estimate)
    parent.append(
      el("small", "Longest delivery estimate ~" + estimate + " min"),
    );
}
function reviewOrder(r) {
  let dialog = $("checkout"),
    summary = $("summary");
  $("checkTitle").textContent =
    r.kind === "confirm again"
      ? "Confirm high-value order"
      : "Review your order";
  summary.replaceChildren();
  for (let item of user.cart.items)
    summary.append(
      el(
        "strong",
        item.quantity + " × " + item.name + " · ₹" + item.quantity * item.price,
      ),
      el(
        "small",
        user.details[item.id]?.restaurant +
          " · " +
          item.veg_type +
          " · Declared allergens: " +
          (item.allergens.join(", ") || "none listed"),
      ),
    );
  totals(summary);
  summary.append(
    el("p", r.message),
    el(
      "small",
      "Review expires within five minutes. Changes require another review. Simulated delivery only.",
    ),
  );
  let ok = btn(r.kind === "confirm" ? "Confirm order" : "Confirm again", () => {
    if (!busy) {
      dialog.close();
      send(r.kind, r.review);
    }
  });
  ok.className = "hot";
  summary.append(
    ok,
    btn("Edit cart", () => {
      dialog.close();
      send("Not yet");
      toggleCart(true);
    }),
    btn("Not yet", () => {
      dialog.close();
      send("Not yet");
    }),
  );
  dialog.showModal();
}
function message(text) {
  const x = el("p", "", "answer");
  for (let part of text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)) {
    if (part.startsWith("**") && part.endsWith("**"))
      x.append(el("strong", part.slice(2, -2)));
    else if (part.startsWith("`") && part.endsWith("`"))
      x.append(el("code", part.slice(1, -1)));
    else x.append(document.createTextNode(part));
  }
  return x;
}
function bind() {
  document
    .querySelectorAll("nav [data-page]")
    .forEach((b) => (b.onclick = () => go(b.dataset.page)));
  $("toggleNav").onclick = () =>
    $("workspace").classList.toggle(smallScreen() ? "navOpen" : "fold");
  $("basket").onclick = () => toggleCart();
  $("filters").onsubmit = (e) => {
    e.preventDefault();
    discover();
  };
  $("checkout").oncancel = () => send("Not yet");
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !document.querySelector("dialog[open]"))
      closePanels();
  });
  $("promptBox").onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      if (!busy) $("compose").requestSubmit();
    }
  };
  $("stop").onclick = () => controller?.abort();
  $("scroll").addEventListener("scroll", (e) => {
    let x = e.target;
    autoScroll = x.scrollTop + x.clientHeight >= x.scrollHeight - 40;
  });
  $("lang").value = $("signupLang").value = localStorage.lang || "en-IN";
  $("lang").onchange = () =>
    (localStorage.lang = $("signupLang").value = $("lang").value);
  $("notice").onclick = () => {
    if (!busy) $("notice").textContent = "";
  };
  let timer;
  new MutationObserver(() => {
    clearTimeout(timer);
    if (!busy)
      timer = setTimeout(() => {
        if (!busy) $("notice").textContent = "";
      }, 5800);
  }).observe($("notice"), { childList: true });
  go("genie");
}
