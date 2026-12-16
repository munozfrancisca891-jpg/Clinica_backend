const formulario = document.querySelector(".formulario form");
const campos = formulario.querySelectorAll(".campo input");

function revisarCampo(campo) {
    const valor = campo.value.trim().normalize("NFC");
    if (campo.validity.badInput) return "Completa una fecha válida.";
    if (!valor) return "Completa este campo.";

    if (campo.dataset.palabras) {
        const palabras = valor.split(" ");
        if (palabras.length > Number(campo.dataset.palabras)) {
            return "El máximo es de " + campo.dataset.palabras + " palabras.";
        }
        if (palabras.some(palabra => [...palabra].length > Number(campo.dataset.largo))) {
            return "Cada palabra admite hasta " + campo.dataset.largo + " caracteres.";
        }
        if (!/^\p{L}+(?:[ ’'-]\p{L}+)*$/u.test(valor)) {
            return "Usa letras y separa los nombres con espacios, guiones o apóstrofes.";
        }
        if (valor.length < 2) return "Ingresa al menos dos letras.";
        if (/(.)\1{3,}/iu.test(valor)) return "Hay cuatro o más letras iguales seguidas.";
    }
    if (campo.name === "fecha_nacimiento") {
        if (campo.validity.rangeUnderflow) return "La fecha supera la edad máxima permitida.";
        if (campo.validity.rangeOverflow) return "La fecha de nacimiento debe ser hoy o anterior.";
    }
    if (campo.name === "telefono") {
        if (!/^[0-9]{9}$/.test(campo.value)) return "Ingresa exactamente 9 dígitos sin espacios.";
        if (/^(\d)\1{8}$/.test(valor)) return "Los 9 dígitos no pueden ser iguales.";
    }
    if (campo.name === "correo") {
        const usuario = valor.split("@")[0];
        if (campo.validity.typeMismatch || !/\.\p{L}{2,}$/u.test(valor) ||
            usuario.length > 64 || /^\.|\.$|\.\./.test(usuario)) {
            return "Ingresa un correo completo, por ejemplo nombre@dominio.cl.";
        }
    }
    return "";
}

function mostrarError(campo) {
    const mensaje = revisarCampo(campo);
    const aviso = document.getElementById(campo.id + "_error");
    aviso.textContent = mensaje;
    campo.setAttribute("aria-invalid", String(Boolean(mensaje)));
    return !mensaje;
}

for (const campo of campos) {
    const ids = new Set((campo.getAttribute("aria-describedby") || "").split(" ").filter(Boolean));
    ids.add(campo.id + "_error");
    campo.setAttribute("aria-describedby", [...ids].join(" "));
    campo.addEventListener("input", () => mostrarError(campo));
    campo.addEventListener("blur", () => mostrarError(campo));
    if (campo.value) mostrarError(campo);
}

// Mostrar todos los errores juntos, incluso si la fecha está incompleta.
formulario.addEventListener("submit", evento => {
    const errores = [...campos].filter(campo => !mostrarError(campo));
    if (errores.length) {
        evento.preventDefault();
        errores[0].focus();
    }
});
formulario.noValidate = true;
