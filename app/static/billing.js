const lines = document.getElementById("lines");

function updateTotal() {
  let paise = 0;
  for (const line of lines.querySelectorAll(".line")) {
    const option = line.querySelector("select").selectedOptions[0];
    const qty = Number(line.querySelector("input").value) || 0;
    paise += (Number(option.dataset.price) || 0) * qty;
  }
  const discount = Number(document.getElementById("discount").value) || 0;
  const total = (paise - Math.round(paise * discount / 100)) / 100;
  document.getElementById("total").textContent = "₹" + total.toFixed(2);
}

document.getElementById("add").addEventListener("click", () => {
  const copy = lines.querySelector(".line").cloneNode(true);
  copy.querySelector("select").value = "";
  copy.querySelector("input").value = 1;
  lines.appendChild(copy);
});

lines.addEventListener("click", (event) => {
  if (event.target.classList.contains("remove") && lines.children.length > 1) {
    event.target.closest(".line").remove();
    updateTotal();
  }
});

document.addEventListener("input", updateTotal);
updateTotal();
