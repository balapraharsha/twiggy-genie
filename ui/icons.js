const paths = {
  genie:
    "M2 11h20q-1 8-9 9l-4 2v-3Q3 18 2 11M7 8c-2-3 3-2 2-5m3 5c-2-3 3-2 2-6m3 6q0-2 2-3",
  discover: "M12 2a10 10 0 1 0 .01 0M16 8l-2 6-6 2 2-6Z",
  history: "M4 6a10 10 0 1 1-1 10M3 2v6h6m3 0v5l4 2",
  orders: "M5 21V3h14v18l-4-2-3 2-3-2ZM9 8h6m-6 4h4",
  group: "M9 4a4 4 0 1 0 .01 0M2 21q0-6 7-6t7 6M16 4q7 3 1 8m1 4q4 1 4 5",
  cart: "M2 9h20l-3 12H5ZM6 9l4-6m8 6-4-6m-5 10v4m6-4v4",
  preferences:
    "M3 7h4m4 0h10M3 17h10m4 0h4M9 5a2 2 0 1 0 .01 0M15 15a2 2 0 1 0 .01 0",
  evaluation: "M3 3v18h18M8 16v-3m5 3V7m5 9V4",
  profile: "M12 3a4 4 0 1 0 .01 0M4 21q1-7 8-7t8 7Z",
  veg: "M5 18Q1 5 21 3q1 19-16 15Zm-2 4L15 10",
  jain: "M12 21Q4 13 12 3q8 10 0 18ZM7 10 2 8q0 12 10 13 10-1 10-13l-5 2",
  egg: "M12 3C6 3 0 21 12 21S18 3 12 3M9 14q0 3 3 3",
  nonveg: "M7 13C2 4 18 0 18 10q0 7-8 6l-4 5-3-3Z",
  spice: "M16 6Q15 15 2 19q10 4 18-7V8Zm2 1q0-4 4-4",
  dessert: "M4 13h16q0 8-8 8t-8-8M6 12q0-6 6-6t6 6M12 6l2-4",
  drink: "M5 8h14l-2 13H7Zm7 4 3-10h5M7 14h10",
  meal: "M2 18h20M4 15a8 8 0 0 1 16 0ZM12 7V4",
  protein: "M3 9v6m3-9v12m12-12v12m3-9v6M6 12h12",
  open: "M4 11v10h16V11M2 10l3-7h14l3 7q-3 4-7 0-3 4-6 0-3 4-7 0",
  activity: "M2 12h5l3-9 4 18 3-9h5",
  tool: "m8 6-6 6 6 6m8-12 6 6-6 6m-2-15-4 18",
  check: "M4 12l5 5L20 6",
  shield: "M12 2 3 6q0 13 9 16 9-3 9-16ZM8 12l3 3 5-6",
  diet: "M2 5h20v14H2ZM12 9a3 3 0 1 0 .01 0",
  budget: "M3 7h18v13H3V6l15-3v4m3 4h-6v5h6",
  confirm: "M12 2a10 10 0 1 0 .01 0M7 12l3 3 6-6",
  block: "M12 2a10 10 0 1 0 .01 0M5 5l14 14",
  memory: "M5 21V3h14v18l-7-5Zm4-13h6",
  lock: "M5 10h14v11H5ZM8 10V7a4 4 0 0 1 8 0v3m-4 4v3",
  plus: "M5 12h14M12 5v14",
  minus: "M5 12h14",
  quantity: "M2 12h5m9 0h6m-3-3v6M10 8l3-1v10",
  preview: "M2 12Q12-3 22 12 12 27 2 12ZM12 9a3 3 0 1 0 .01 0",
  approve: "M5 11l5 5L21 5M4 21h16",
  cook: "M4 11h16v6q0 4-8 4t-8-4Zm-2 2h2m16 0h2M8 7q-2-2 1-4m4 4q-2-2 1-4",
  delivery:
    "M2 17V5h13v12H8m7-8h4l3 5v3h-2M6 15a3 3 0 1 0 .01 0M18 15a3 3 0 1 0 .01 0",
  done: "m2 12 5 5L18 6m-7 8 3 3 8-9",
  close: "M5 5l14 14M5 19 19 5",
  voice: "M9 6a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 11a7 7 0 0 0 14 0m-7 7v4",
  sound: "M3 9h4l5-5v16l-5-5H3Zm13-1q4 4 0 8m3-11q6 7 0 14",
  send: "M12 21V3M4 11l8-8 8 8",
  stop: "M5 5h14v14H5Z",
  retry: "M3 10a9 9 0 1 1 2 8M3 4v6h6",
  copy: "M8 8h13v13H8ZM4 16H3V3h13v1",
  expand: "m6 9 6 6 6-6",
  collapse: "m6 15 6-6 6 6",
  search: "M10 3a7 7 0 1 0 .01 0M16 16l5 5",
  settings: "M3 7h18M3 17h18M8 4v6m8 4v6",
  menu: "M3 6h18M3 12h14M3 18h18",
  moon: "M20 15A9 9 0 0 1 9 3a9.5 9.5 0 1 0 11 12",
  arrow: "M3 12h18m-7-7 7 7-7 7",
  pin: "M12 22Q-4 3 12 3t0 19ZM12 8a2 2 0 1 0 .01 0",
};
function icon(name) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("viewBox", "0 0 24 24");
  s.classList.add("icon");
  const path = document.createElementNS(s.namespaceURI, "path");
  path.setAttribute("d", paths[name]);
  s.append(path);
  return s;
}
function decorate(root = document) {
  root.querySelectorAll("[data-i]").forEach((e) => {
    e.prepend(icon(e.dataset.i));
    e.removeAttribute("data-i");
  });
}
decorate();
function toggleTheme() {
  const next =
    document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  localStorage.theme = next;
}
document.querySelector("#theme").onclick = toggleTheme;
