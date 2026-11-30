const quizForm = document.getElementById("quiz-form");

if (quizForm) {
    const questions = [
        {
            name: "q1",
            answer: "translate",
            explanation: "DNS translates domain names into IP addresses.",
        },
        {
            name: "q2",
            answer: "provide",
            explanation: "A web server responds to requests with website resources or data.",
        },
        {
            name: "q3",
            answer: "connection",
            explanation: "HTTPS encrypts data sent between your browser and a website.",
        },
        {
            name: "q4",
            answer: "services",
            explanation: "Cloud computing provides computing resources and services over a network.",
        },
    ];

    const result = document.getElementById("quiz-result");
    const resetButton = quizForm.querySelector(".quiz-reset");

    quizForm.addEventListener("submit", (event) => {
        event.preventDefault();

        const answers = new FormData(quizForm);
        let score = 0;

        questions.forEach((question) => {
            const isCorrect = answers.get(question.name) === question.answer;
            const feedback = document.getElementById(`${question.name}-feedback`);

            if (isCorrect) {
                score += 1;
            }

            feedback.className = `quiz-feedback ${isCorrect ? "is-correct" : "is-incorrect"}`;
            feedback.textContent = `${isCorrect ? "Correct!" : "Not quite."} ${question.explanation}`;
        });

        result.textContent = `You scored ${score} out of ${questions.length}. ${
            score === questions.length
                ? "Excellent work!"
                : "Review the explanations and try again."
        }`;
        resetButton.hidden = false;
    });

    quizForm.addEventListener("reset", () => {
        questions.forEach((question) => {
            const feedback = document.getElementById(`${question.name}-feedback`);

            feedback.className = "quiz-feedback";
            feedback.textContent = "";
        });

        result.textContent = "";
        resetButton.hidden = true;
    });
}
