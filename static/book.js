const chapters = Array.from(document.querySelectorAll("main section"));
const links = Array.from(document.querySelectorAll("nav a"));
const menu = document.querySelector("aside");
function openChapter() {
  const i = Math.max(
    0,
    chapters.findIndex((c) => "#" + c.id === location.hash),
  );
  const active = chapters[i];
  chapters.forEach((c, j) => {
    c.classList.toggle("visible", j === i);
    links[j].classList.toggle("active", j === i);
  });
  document.querySelector("#counter").textContent =
    "Глава " + (i + 1) + " / " + chapters.length;
  document.querySelector(".start").hidden = i !== 0;
  const slot = active.querySelector(".insert");
  if (!slot.children.length) slot.append(prediction(intros[i]));
  document.body.classList.remove("menu");
  menu.scrollTop = Math.max(0, links[i].offsetTop - 180);
  window.scrollTo(0, 0);
}
chapters.forEach((c, i) => {
  if (i + 1 < chapters.length) {
    const n = document.createElement("a");
    n.href = links[i + 1].hash;
    n.className = "next";
    n.textContent = "Дальше → " + links[i + 1].textContent;
    c.append(n);
  }
});
const search = menu.querySelector("input"),
  keywords = chapters.map((c, i) =>
    [
      links[i].textContent,
      links[i].parentNode.firstChild.textContent,
      intros[i].title,
      ...Array.from(c.querySelectorAll("h3"), (e) => e.textContent),
    ]
      .join(" ")
      .toLowerCase(),
  );
search.oninput = () => {
  links.forEach(
    (a, i) =>
      (a.hidden = !keywords[i].includes(search.value.toLowerCase().trim())),
  );
  for (const g of menu.querySelectorAll(".group"))
    g.hidden = !g.querySelector("a:not([hidden])");
};
document.querySelector("#contents").onclick = () =>
  document.body.classList.toggle("menu");
menu.onclick = (e) => {
  if (e.target.closest("a")) document.body.classList.remove("menu");
};
const modal = document.querySelector("dialog"),
  frame = modal.querySelector("iframe");
document.querySelector("#close").onclick = () => modal.close();
modal.onclose = () => frame.removeAttribute("srcdoc");
for (const b of document.querySelectorAll("[data-visual]"))
  b.onclick = () => {
    modal.showModal();
    frame.srcdoc = atlasPage.replaceAll(
      "location.hash.slice(1)",
      JSON.stringify(b.dataset.visual),
    );
  };
window.onhashchange = openChapter;
openChapter();
