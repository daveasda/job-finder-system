document.getElementById('check-skill').addEventListener('click', async () => {
    const response = await fetch('http://localhost:8000/score', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            "skill_name": "Python",
            "level": "intermediate",
            "inactive_months": 2
        })
    });
    const data = await response.json();
    document.getElementById('score').innerText = data.score + "/100";
});