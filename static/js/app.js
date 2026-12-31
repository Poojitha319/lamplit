// Mobile menu
const menuButton = document.querySelector(".menu-btn");
const menu = document.getElementById("menu");
menuButton.addEventListener("click", () => {
  const open = menu.classList.toggle("open");
  menuButton.setAttribute("aria-expanded", open);
  menuButton.textContent = open ? "Close" : "Menu";
});

// Save or remove a book without reloading. The label follows the server's answer.
document.querySelectorAll(".booklist-form").forEach((form) => {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      const response = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest" },
      });
      if (response.redirected) return window.location.reload(); // logged out meanwhile
      if (!response.ok) throw new Error(response.status);
      const { added } = await response.json();
      button.textContent = added ? "Remove from booklist" : "Save to booklist";
      button.classList.toggle("is-saved", added);
      form.closest("li, .book").querySelector(".cover").classList.toggle("saved", added);
    } catch {
      button.textContent = "Not saved. Try again";
    } finally {
      button.disabled = false;
    }
  });
});
