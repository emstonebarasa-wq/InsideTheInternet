const signinForm = document.getElementById('signin-form');
const signinMessage = document.getElementById('signin-message');

signinForm.addEventListener('submit', function (event) {
    event.preventDefault();

    const username = document.getElementById('username').value.trim();
    signinMessage.textContent = `Welcome, ${username}! Sign-in demo completed.`;
});
