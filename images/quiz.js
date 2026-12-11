const quizForm = document.getElementById("quiz-form");

if (quizForm) {
    const result = document.getElementById("quiz-result");
    const resetButton = quizForm.querySelector(".quiz-reset");
    const csrfToken = document.querySelector('meta[name="csrf-token"]').content;

    quizForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!quizForm.reportValidity()) {
            return;
        }

        const submitButton = quizForm.querySelector('[type="submit"]');
        submitButton.disabled = true;
        result.textContent = "Checking your answers…";

        try {
            const response = await fetch(quizForm.dataset.submitUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRF-Token": csrfToken,
                },
                body: JSON.stringify({
                    answers: Object.fromEntries(new FormData(quizForm).entries()),
                }),
            });
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || "Your answers could not be checked.");
            }

            Object.entries(data.feedback).forEach(([name, message]) => {
                const feedback = document.getElementById(`${name}-feedback`);
                feedback.className = `quiz-feedback ${message.startsWith("Correct!") ? "is-correct" : "is-incorrect"}`;
                feedback.textContent = message;
            });
            result.textContent = `You scored ${data.score} out of ${data.total}.${data.saved ? " Your result has been saved to your progress." : " Sign in to save this result."}`;
            if (!data.saved) {
                const signInLink = document.createElement("a");
                signInLink.href = "/login";
                signInLink.textContent = " Sign in";
                result.append(signInLink);
            }
            resetButton.hidden = false;
        } catch (error) {
            result.textContent = error.message;
        } finally {
            submitButton.disabled = false;
        }
    });

    quizForm.addEventListener("reset", () => {
        quizForm.querySelectorAll(".quiz-feedback").forEach((feedback) => {
            feedback.className = "quiz-feedback";
            feedback.textContent = "";
        });
        result.textContent = "";
        resetButton.hidden = true;
    });
}
