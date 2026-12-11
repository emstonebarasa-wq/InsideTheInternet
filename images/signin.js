const registerForm = document.getElementById("register-form");

if (registerForm) {
    const password = document.getElementById("password");
    const confirmation = document.getElementById("confirm-password");

    function validatePasswords() {
        confirmation.setCustomValidity(
            password.value === confirmation.value ? "" : "Passwords must match."
        );
    }

    password.addEventListener("input", validatePasswords);
    confirmation.addEventListener("input", validatePasswords);
}
