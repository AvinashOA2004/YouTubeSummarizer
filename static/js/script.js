let currentStudyNotes = [];
let currentCardIndex = 0;

function toggleCompareMode() {
    const isCompare = document.getElementById('compare-mode').checked;
    const url2Container = document.getElementById('container-url2');
    url2Container.style.display = isCompare ? 'block' : 'none';
}

async function startSummarization() {
    const url1 = document.getElementById('url1').value.trim();
    const url2 = document.getElementById('url2').value.trim();
    const length = document.getElementById('summary-length').value;
    const studyMode = document.getElementById('study-mode').checked;
    const compareMode = document.getElementById('compare-mode').checked;

    const btn = document.getElementById('summarize-btn');
    const btnText = btn.querySelector('.btn-text');
    const loader = btn.querySelector('.loader');
    const resultsSection = document.getElementById('results-section');
    const errorSection = document.getElementById('error-section');

    if (!url1) {
        showError("Please enter at least one YouTube URL.");
        return;
    }

    // Reset UI
    errorSection.style.display = 'none';
    resultsSection.style.display = 'none';
    btn.disabled = true;
    btnText.textContent = "Processing Intelligence...";
    loader.style.display = 'block';

    try {
        const response = await fetch('/summarize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                url1,
                url2: compareMode ? url2 : null,
                length,
                study_mode: studyMode,
                compare_mode: compareMode
            })
        });

        if (!response.ok) {
            throw new Error(`Server returned ${response.status}`);
        }

        const data = await response.json();
        if (data.error) {
            showError(data.error);
        } else {
            renderResults(data);
        }
    } catch (err) {
        showError("Failed to connect to server: " + err.message);
    } finally {
        btn.disabled = false;
        btnText.textContent = "Generate Intelligence";
        loader.style.display = 'none';
    }
}

function showError(msg) {
    const errorSection = document.getElementById('error-section');
    const errorMsg = document.getElementById('error-message');
    errorMsg.textContent = msg;
    errorSection.style.display = 'block';
    window.scrollTo({ top: errorSection.offsetTop - 100, behavior: 'smooth' });
}

function renderResults(data) {
    const resultsSection = document.getElementById('results-section');
    resultsSection.innerHTML = '';
    resultsSection.style.display = 'block';

    if (data.compare) {
        const overview = document.createElement('div');
        overview.className = "comparison-overview glass";
        
        const v1Tone = data.video1 ? data.video1.tone : 'N/A';
        const v2Tone = data.video2 ? data.video2.tone : 'N/A';
        const v1Keywords = (data.video1 && data.video1.keywords) ? data.video1.keywords.slice(0, 3).join(', ') : 'N/A';
        const v2Keywords = (data.video2 && data.video2.keywords) ? data.video2.keywords.slice(0, 3).join(', ') : 'N/A';

        overview.innerHTML = `
            <h3><i class="fas fa-balance-scale"></i> Comparison Overview</h3>
            <div class="comp-table">
                <div class="comp-row head">
                    <div>Feature</div><div>Video 1</div><div>Video 2</div>
                </div>
                <div class="comp-row">
                    <div>Tone</div><div>${v1Tone}</div><div>${v2Tone}</div>
                </div>
                <div class="comp-row">
                    <div>Keywords</div>
                    <div>${v1Keywords}</div>
                    <div>${v2Keywords}</div>
                </div>
            </div>
        `;
        resultsSection.appendChild(overview);
    }

    const container = document.createElement('div');
    container.className = `results-grid ${data.compare ? 'comparison' : ''}`;

    container.appendChild(createResultCard(data.video1, data.compare ? "Video 1" : "Summary"));
    if (data.compare && data.video2) {
        container.appendChild(createResultCard(data.video2, "Video 2"));
    }

    resultsSection.appendChild(container);
    window.scrollTo({ top: resultsSection.offsetTop - 50, behavior: 'smooth' });
}

function createResultCard(videoData, label) {
    const card = document.createElement('div');
    card.className = "res-card glass";

    const stampedSummaries = videoData.stamped_summaries || [];
    const stampedItemsHtml = stampedSummaries.map(item => `
        <div class="stamp-item" onclick="openVideoAt('${videoData.video_id}', ${item.timestamp})">
            <span class="stamp-time">${item.time_display}</span>
            <span class="stamp-text">${item.text}</span>
        </div>
    `).join('');

    const keywords = videoData.keywords || [];
    const tagsHtml = keywords.map(kw => `<span class="tag">#${kw}</span>`).join('');

    let studyNotesHtml = '';
    const studyNotes = videoData.study_notes;
    if (studyNotes && studyNotes.length > 0) {
        studyNotesHtml = `
            <div class="study-notes-container">
                <h4>📚 Study Notes Mode</h4>
                ${studyNotes.map(section => `
                    <div class="study-section">
                        <h5>${section.heading || 'Key Point'}</h5>
                        <ul>
                            ${(section.points || []).map(p => `<li>${p}</li>`).join('')}
                        </ul>
                    </div>
                `).join('')}
            </div>
        `;
    }

    card.innerHTML = `
        <div class="badge">${label}</div>
        <div class="video-meta">
            <div class="thumbnail-placeholder"><i class="fab fa-youtube"></i></div>
            <div class="video-info">
                <h3>Video Insights</h3>
                <span class="badge tone-badge">${videoData.tone} Tone</span>
            </div>
        </div>

        <div class="summary-content">
            <p class="summary-text">${videoData.main_summary}</p>
            <div class="tags">${tagsHtml}</div>
            
            ${studyNotesHtml}

            <div class="actions-row">
                <button class="secondary-btn" onclick='downloadPDF(${JSON.stringify(videoData).replace(/'/g, "&#39;")})'>
                    <i class="fas fa-file-pdf"></i> Export PDF
                </button>
                ${studyNotes ? `
                <button class="secondary-btn" onclick='openFlashcards(${JSON.stringify(studyNotes).replace(/'/g, "&#39;")})'>
                    <i class="fas fa-layer-group"></i> Active Recall Mode
                </button>` : ''}
            </div>

            <div class="stamped-summary">
                <h4><i class="fas fa-clock"></i> Time-Stamped Insights</h4>
                <div class="stamps-list">${stampedItemsHtml}</div>
            </div>
        </div>
    `;

    return card;
}

function openVideoAt(videoId, seconds) {
    window.open(`https://www.youtube.com/watch?v=${videoId}&t=${seconds}s`, '_blank');
}

// Flashcard Logic
function openFlashcards(notes) {
    currentStudyNotes = notes;
    currentCardIndex = 0;
    updateFlashcard();
    document.getElementById('flashcard-modal').classList.add('active');
}

function closeFlashcards() {
    document.getElementById('flashcard-modal').classList.remove('active');
}

function updateFlashcard() {
    const card = currentStudyNotes[currentCardIndex];
    document.getElementById('card-heading').textContent = card.heading;
    document.getElementById('card-body').innerHTML = `<ul>${card.points.map(p => `<li>${p}</li>`).join('')}</ul>`;
    document.getElementById('current-card').textContent = currentCardIndex + 1;
    document.getElementById('total-cards').textContent = currentStudyNotes.length;
    document.querySelector('.flashcard').classList.remove('flipped');
}

function flipCard() {
    document.querySelector('.flashcard').classList.toggle('flipped');
}

function nextCard(e) {
    e.stopPropagation();
    if (currentCardIndex < currentStudyNotes.length - 1) {
        currentCardIndex++;
        updateFlashcard();
    }
}

function prevCard(e) {
    e.stopPropagation();
    if (currentCardIndex > 0) {
        currentCardIndex--;
        updateFlashcard();
    }
}

// PDF Export Logic
async function downloadPDF(videoData) {
    try {
        const response = await fetch('/export-pdf', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ video_data: videoData })
        });

        if (response.ok) {
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `Summary_${videoData.video_id}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
        } else {
            alert("Failed to generate PDF");
        }
    } catch (err) {
        console.error("PDF Error:", err);
    }
}

