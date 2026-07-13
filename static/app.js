document.addEventListener('DOMContentLoaded', () => {
    const caseSelect = document.getElementById('case-select');
    const runBtn = document.getElementById('run-btn');
    const resultsContainer = document.getElementById('results-container');
    const loadingSpinner = document.getElementById('loading-spinner');
    const agentTracker = document.getElementById('agent-tracker');
    const cachedToggle = document.getElementById('cached-toggle');
    const stepControls = document.getElementById('step-controls');
    const nextClaimBtn = document.getElementById('next-claim-btn');

    // Mode Toggle Elements
    const modeValidated = document.getElementById('mode-validated');
    const modeLive = document.getElementById('mode-live');
    const validatedControls = document.getElementById('validated-controls');
    const liveControls = document.getElementById('live-controls');

    // Live Analysis Elements
    const liveCaseSelect = document.getElementById('live-case-select');
    const exampleClaimsContainer = document.getElementById('example-claims');
    const customClaimInput = document.getElementById('custom-claim-input');
    const runLiveBtn = document.getElementById('run-live-btn');

    let currentResults = [];
    let currentIndex = 0;

    // Fetch available cases for validated mode
    fetch('/api/cases')
        .then(res => res.json())
        .then(cases => {
            cases.forEach(c => {
                const option = document.createElement('option');
                option.value = c.id;
                option.textContent = c.name;
                caseSelect.appendChild(option);
            });
        });

    // --- Mode Switching Logic ---
    modeValidated.addEventListener('click', () => {
        modeValidated.classList.add('active');
        modeLive.classList.remove('active');
        validatedControls.classList.remove('hidden');
        liveControls.classList.add('hidden');
        resultsContainer.innerHTML = '';
        stepControls.classList.add('hidden');
        agentTracker.classList.add('hidden');
    });

    modeLive.addEventListener('click', () => {
        modeLive.classList.add('active');
        modeValidated.classList.remove('active');
        liveControls.classList.remove('hidden');
        validatedControls.classList.add('hidden');
        resultsContainer.innerHTML = '';
        stepControls.classList.add('hidden');
        agentTracker.classList.add('hidden');
        updateExamples();
    });

    // --- Live Analysis Logic ---
    const exampleClaims = {
        "A": [
            "All our cotton products are made from organic cotton",
            "Our packaging is 100% recycled",
            "We are a carbon-neutral company"
        ],
        "B": [
            "We reduced our greenhouse gas emissions by 15% in 2025",
            "Our main factory runs on 100% renewable electricity"
        ],
        "C": [
            "This product line is certified Fair Trade",
            "We use zero plastic in our premium line"
        ]
    };

    function updateExamples() {
        const caseId = liveCaseSelect.value;
        const examples = exampleClaims[caseId] || [];
        exampleClaimsContainer.innerHTML = '';
        examples.forEach(claim => {
            const pill = document.createElement('div');
            pill.className = 'example-pill';
            pill.textContent = claim;
            pill.addEventListener('click', () => {
                customClaimInput.value = claim;
            });
            exampleClaimsContainer.appendChild(pill);
        });
    }

    liveCaseSelect.addEventListener('change', updateExamples);
    // Initialize examples
    updateExamples();

    runLiveBtn.addEventListener('click', () => {
        const claim = customClaimInput.value.trim();
        const caseId = liveCaseSelect.value;
        if (!claim) {
            alert("Please type or select a claim to analyze.");
            return;
        }

        resultsContainer.innerHTML = '';
        stepControls.classList.add('hidden');
        runLiveBtn.disabled = true;
        runLiveBtn.textContent = "Analyzing... (This may take up to 45s)";
        agentTracker.classList.remove('hidden');
        
        const steps = document.querySelectorAll('.step');
        steps.forEach(s => s.classList.remove('active'));
        
        // Animate the tracker once and hold on Reviewer while waiting for API
        let currentStep = 0;
        const interval = setInterval(() => {
            if (currentStep < steps.length) {
                steps.forEach(s => s.classList.remove('active'));
                steps[currentStep].classList.add('active');
                currentStep++;
            } else {
                clearInterval(interval);
            }
        }, 1200);

        fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ claim, case_id: caseId })
        })
        .then(async res => {
            clearInterval(interval);
            steps.forEach(s => s.classList.remove('active'));
            runLiveBtn.disabled = false;
            runLiveBtn.textContent = "⚡ Run Live Analysis";
            
            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                throw new Error(data.error || "Failed to analyze claim");
            }
            return res.json();
        })
        .then(data => {
            if (data && data.length > 0) {
                renderSingleResult(data[0]);
            }
        })
        .catch(err => {
            clearInterval(interval);
            steps.forEach(s => s.classList.remove('active'));
            runLiveBtn.disabled = false;
            runLiveBtn.textContent = "⚡ Run Live Analysis";
            alert(err.message);
            console.error(err);
        });
    });

    // --- Validated Cases Logic ---
    runBtn.addEventListener('click', () => {
        const caseId = caseSelect.value;
        const useCached = cachedToggle.checked;
        
        resultsContainer.innerHTML = '';
        agentTracker.classList.add('hidden');
        stepControls.classList.add('hidden');
        loadingSpinner.classList.remove('hidden');
        resultsContainer.appendChild(loadingSpinner);
        
        currentResults = [];
        currentIndex = 0;

        if (useCached) {
            fetch(`/api/results/${caseId}`)
                .then(res => res.json())
                .then(data => {
                    handleDataLoaded(data);
                })
                .catch(err => {
                    loadingSpinner.textContent = 'Error loading results.';
                    console.error(err);
                });
        } else {
            setTimeout(() => {
                fetch(`/api/results/${caseId}`)
                    .then(res => res.json())
                    .then(data => {
                        handleDataLoaded(data);
                    });
            }, 3000);
        }
    });

    function handleDataLoaded(data) {
        loadingSpinner.classList.add('hidden');
        if (!data || data.length === 0) {
            resultsContainer.innerHTML = '<p>No results found for this case.</p>';
            return;
        }
        currentResults = data;
        currentIndex = 0;
        
        stepControls.classList.remove('hidden');
        nextClaimBtn.textContent = `Process Claim 1 of ${currentResults.length}`;
        nextClaimBtn.disabled = false;
    }

    nextClaimBtn.addEventListener('click', () => {
        if (currentIndex >= currentResults.length) return;
        
        nextClaimBtn.disabled = true;
        nextClaimBtn.textContent = 'Agents Processing...';
        agentTracker.classList.remove('hidden');
        
        const steps = document.querySelectorAll('.step');
        steps.forEach(s => s.classList.remove('active'));
        
        let currentStep = 0;
        const interval = setInterval(() => {
            if (currentStep < steps.length) {
                steps.forEach(s => s.classList.remove('active'));
                steps[currentStep].classList.add('active');
                currentStep++;
            } else {
                clearInterval(interval);
                steps.forEach(s => s.classList.remove('active'));
                
                renderSingleResult(currentResults[currentIndex]);
                
                currentIndex++;
                
                if (currentIndex < currentResults.length) {
                    nextClaimBtn.textContent = `Process Claim ${currentIndex + 1} of ${currentResults.length}`;
                    nextClaimBtn.disabled = false;
                } else {
                    nextClaimBtn.textContent = 'All Claims Processed';
                    nextClaimBtn.style.background = '#10b981'; // Green when done
                    nextClaimBtn.disabled = true;
                }
            }
        }, 1000);
    });

    // --- Rendering ---
    function renderSingleResult(result) {
        const card = document.createElement('div');
        card.className = 'claim-card';
        
        const assessment = result.assessment;
        const verdictClass = assessment.verdict.replace(/ /g, '-').toLowerCase();
        
        const isRevised = result.reviewer_action === 'REVISE';
        const reviewerClass = isRevised ? 'reviewer-revised' : 'reviewer-agreed';
        const reviewerText = isRevised ? '🚨 Reviewer Action: REVISED' : '✅ Reviewer Action: AGREED';

        let caveatHtml = '';
        if (assessment.caveat) {
            caveatHtml = `<div class="caveat"><strong>Caveat:</strong> ${assessment.caveat}</div>`;
        }
        
        let reliedOnHtml = '<ul>';
        if (assessment.relied_on && assessment.relied_on.length > 0) {
            assessment.relied_on.forEach(item => {
                reliedOnHtml += `<li>${item}</li>`;
            });
        } else {
            reliedOnHtml += '<li>None</li>';
        }
        reliedOnHtml += '</ul>';

        card.innerHTML = `
            <div class="card-header">
                <h2>"${assessment.claim}"</h2>
            </div>
            <div class="badges">
                <span class="verdict-badge ${verdictClass}">${assessment.verdict}</span>
                <span class="confidence-badge">Confidence: ${assessment.confidence}</span>
                <span class="reviewer-badge ${reviewerClass}">${reviewerText}</span>
            </div>
            <div class="card-body">
                <div class="reasoning">
                    <strong>Reasoning:</strong>
                    <p>${assessment.reasoning}</p>
                </div>
                ${caveatHtml}
                <div class="relied-on">
                    <strong>Evidence Relied On:</strong>
                    ${reliedOnHtml}
                </div>
            </div>
        `;
        
        resultsContainer.appendChild(card);
        card.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
});
