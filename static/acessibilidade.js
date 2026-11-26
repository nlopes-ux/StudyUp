(function () {
  const html = document.documentElement;
  const btnAumentar = document.getElementById("btn-aumentar-fonte");
  const btnDiminuir = document.getElementById("btn-diminuir-fonte");
  const btnResetar = document.getElementById("btn-resetar-fonte");
  const btnContraste = document.getElementById("btn-alto-contraste");

  let tamanhoFonte = parseInt(localStorage.getItem("studyup_fonte") || "100", 10);
  if (Number.isNaN(tamanhoFonte) || tamanhoFonte < 85 || tamanhoFonte > 130) {
    tamanhoFonte = 100;
  }

  function aplicarFonte(valor) {
    tamanhoFonte = Math.min(130, Math.max(85, valor));
    html.style.fontSize = tamanhoFonte + "%";
    localStorage.setItem("studyup_fonte", String(tamanhoFonte));
  }

  function aplicarContraste(ativo) {
    html.classList.toggle("alto-contraste", ativo);
    if (btnContraste) {
      btnContraste.setAttribute("aria-pressed", ativo ? "true" : "false");
    }
    localStorage.setItem("studyup_contraste", ativo ? "1" : "0");
  }

  aplicarFonte(tamanhoFonte);
  aplicarContraste(localStorage.getItem("studyup_contraste") === "1");

  if (btnAumentar) btnAumentar.addEventListener("click", () => aplicarFonte(tamanhoFonte + 10));
  if (btnDiminuir) btnDiminuir.addEventListener("click", () => aplicarFonte(tamanhoFonte - 10));
  if (btnResetar) btnResetar.addEventListener("click", () => aplicarFonte(100));
  if (btnContraste) {
    btnContraste.addEventListener("click", () => {
      aplicarContraste(!html.classList.contains("alto-contraste"));
    });
  }
})();
