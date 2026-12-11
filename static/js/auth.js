/* Botão de exibir/ocultar senha e detector imediato de Caps Lock */
(function () {
  "use strict";

  document.querySelectorAll("[data-toggle-senha]").forEach(function (botao) {
    botao.addEventListener("click", function () {
      var campo = document.getElementById(botao.getAttribute("data-toggle-senha"));
      if (!campo) return;
      var mostrando = campo.type === "text";
      campo.type = mostrando ? "password" : "text";
      botao.setAttribute("aria-label", mostrando ? "Mostrar senha" : "Ocultar senha");
      botao.textContent = mostrando ? "👁" : "🙈";
    });
  });

  document.querySelectorAll("input[data-caps-alerta]").forEach(function (campo) {
    var aviso = document.getElementById(campo.getAttribute("data-caps-alerta"));
    if (!aviso) return;

    function verificar(evento) {
      var ativo = evento.getModifierState && evento.getModifierState("CapsLock");
      aviso.classList.toggle("visivel", !!ativo);
    }

    campo.addEventListener("keydown", verificar);
    campo.addEventListener("keyup", verificar);
    campo.addEventListener("blur", function () { aviso.classList.remove("visivel"); });
  });
})();

/* Confirmação antes de ações destrutivas: <form data-confirmar="Mensagem"> */
(function () {
  "use strict";
  document.querySelectorAll("[data-confirmar]").forEach(function (elemento) {
    elemento.addEventListener("submit", function (evento) {
      if (!window.confirm(elemento.getAttribute("data-confirmar"))) {
        evento.preventDefault();
      }
    });
  });
})();
