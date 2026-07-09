const categorySelect = document.getElementById('category-select');
const questionPanel = document.getElementById('question-panel');
const feedbackPanel = document.getElementById('feedback-panel');
const donePanel = document.getElementById('done-panel');

let currentCategory = null;
let currentQuestionId = null;
let answeredCount = 0;

document.querySelectorAll('.category-btn').forEach(btn => {
    btn.addEventListener('click', () => startSession(btn.dataset.category, btn.textContent));
});

async function startSession(category, label) {
    currentCategory = category;
    answeredCount = 0;
    const res = await fetch('/start_session', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category })
    });
    const data = await res.json();
    if (data.error) return alert('Could not start session.');

    categorySelect.classList.add('hidden');
    feedbackPanel.classList.add('hidden');
    donePanel.classList.add('hidden');
    questionPanel.classList.remove('hidden');

    document.getElementById('category-tag').textContent = label;
    renderQuestion(data.question);
}

function renderQuestion(question) {
    currentQuestionId = question.id;
    document.getElementById('question-text').textContent = question.question;
    document.getElementById('answer-box').value = '';
    document.getElementById('progress-tag').textContent = `Question ${answeredCount + 1}`;
}

document.getElementById('submit-btn').addEventListener('click', submitAnswer);
document.getElementById('skip-btn').addEventListener('click', async () => {
    answeredCount++;
    await fetchNext();
});
document.getElementById('next-btn').addEventListener('click', async () => {
    feedbackPanel.classList.add('hidden');
    questionPanel.classList.remove('hidden');
    await fetchNext();
});

async function submitAnswer() {
    const answer = document.getElementById('answer-box').value.trim();
    if (!answer) {
        alert('Please write an answer before submitting.');
        return;
    }
    const submitBtn = document.getElementById('submit-btn');
    submitBtn.disabled = true;
    submitBtn.textContent = 'Analyzing...';

    const res = await fetch('/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question_id: currentQuestionId, answer })
    });
    const data = await res.json();

    submitBtn.disabled = false;
    submitBtn.textContent = 'Submit Answer';

    if (data.error) {
        alert('Something went wrong analyzing your answer.');
        return;
    }

    answeredCount++;
    renderFeedback(data.feedback);
    questionPanel.classList.add('hidden');
    feedbackPanel.classList.remove('hidden');
}

function renderFeedback(fb) {
    const scoreCircle = document.getElementById('score-circle');
    scoreCircle.style.setProperty('--pct', fb.overall_score);
    document.getElementById('score-value').textContent = fb.overall_score;
    document.getElementById('verdict-text').textContent = fb.verdict;

    setBar('semantic', fb.semantic_score);
    setBar('keyword', fb.keyword_coverage.coverage_pct);
    setBar('filler', fb.filler_analysis.filler_ratio_pct);

    const missedBox = document.getElementById('missed-keywords');
    const missedList = document.getElementById('missed-list');
    if (fb.keyword_coverage.missed && fb.keyword_coverage.missed.length) {
        missedList.textContent = fb.keyword_coverage.missed.join(', ');
        missedBox.classList.remove('hidden');
    } else {
        missedBox.classList.add('hidden');
    }

    const tipsList = document.getElementById('tips-list');
    tipsList.innerHTML = '';
    fb.tips.forEach(tip => {
        const li = document.createElement('li');
        li.textContent = tip;
        tipsList.appendChild(li);
    });
}

function setBar(name, pct) {
    document.getElementById(`bar-${name}`).style.width = `${Math.min(pct, 100)}%`;
    document.getElementById(`val-${name}`).textContent = `${pct}%`;
}

async function fetchNext() {
    const res = await fetch('/next_question', { method: 'POST' });
    const data = await res.json();
    if (data.done) {
        questionPanel.classList.add('hidden');
        feedbackPanel.classList.add('hidden');
        donePanel.classList.remove('hidden');
        return;
    }
    renderQuestion(data.question);
}
