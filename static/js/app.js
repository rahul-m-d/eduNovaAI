/* =========================================================
   EDUNOVA AI - FRONTEND
   COMPLETE VERSION
========================================================= */


/* =========================================================
   ELEMENTS
========================================================= */

const chatBox =
    document.getElementById("chat-box");

const chatInput =
    document.getElementById("chat-input");

const sendBtn =
    document.getElementById("send-btn");

const micBtn =
    document.getElementById("mic-btn");

const themeBtn =
    document.getElementById("theme-btn");

const languageSelect =
    document.getElementById("language-select");

const accuracyProgress =
    document.getElementById("accuracy-progress");

const accuracyValue =
    document.querySelector(".accuracy-value");

const welcomeTime =
    document.getElementById("welcome-time");

const floatingAI =
    document.getElementById("floating-ai");

const authStatus = document.getElementById("auth-status");
const authForm = document.getElementById("auth-form");
const authUsername = document.getElementById("auth-username");
const authPassword = document.getElementById("auth-password");
const registerBtn = document.getElementById("register-btn");
const loginBtn = document.getElementById("login-btn");
const logoutBtn = document.getElementById("logout-btn");

const searchPanel =
    document.getElementById("search-panel");

const closeSearch =
    document.getElementById("close-search");

const searchResults =
    document.getElementById("search-results");


/* =========================================================
   STUDENT PROFILE ELEMENTS
========================================================= */

const profileForm =
    document.getElementById("student-profile-form");

const saveProfileBtn =
    document.getElementById("save-profile-btn");

const recommendationBtn =
    document.getElementById("recommendation-btn");

const profileStatus =
    document.getElementById("profile-status");

const recommendationResults =
    document.getElementById("recommendation-results");
const assessmentQuestionsEl = document.getElementById("assessment-questions");
const assessmentBtn = document.getElementById("assessment-btn");
const assessmentResult = document.getElementById("assessment-result");
const motivationBox = document.getElementById("motivation-box");
const historyList = document.getElementById("history-list");
const exportShortlistBtn = document.getElementById("export-shortlist");
const studentScoreBadge = document.getElementById("student-score-badge");
const studentScoreLevel = document.getElementById("student-score-level");
const scoreMarks = document.getElementById("score-marks");
const scoreCourse = document.getElementById("score-course");
const scoreFit = document.getElementById("score-fit");
const studentScoreMessage = document.getElementById("student-score-message");


/* =========================================================
   CLOCK
========================================================= */

function updateTime() {

    const now = new Date();

    const hours =
        String(now.getHours()).padStart(2, "0");

    const minutes =
        String(now.getMinutes()).padStart(2, "0");

    if (welcomeTime) {

        welcomeTime.textContent =
            `${hours}:${minutes}`;
    }
}


updateTime();

setInterval(updateTime, 30000);


/* =========================================================
   ADD USER MESSAGE
========================================================= */

function addUserMessage(text) {

    if (!chatBox) {
        return;
    }

    const wrapper =
        document.createElement("div");

    wrapper.className =
        "message user-message";

    wrapper.innerHTML = `
        <div class="user-bubble">
            ${escapeHtml(text)}
        </div>
    `;

    chatBox.appendChild(wrapper);

    scrollChat();
}


/* =========================================================
   ADD AI MESSAGE
========================================================= */

function addAIMessage(answer, results = []) {

    if (!chatBox) {
        return;
    }

    const wrapper =
        document.createElement("div");

    wrapper.className =
        "message bot-message";

    const resultHTML =
        createResultsHTML(results);

    wrapper.innerHTML = `

        <div class="bot-avatar">
            ◉
        </div>

        <div class="message-content">

            <div class="message-name">
                EDUNOVA AI
            </div>

            <div class="ai-response">
                ${escapeHtml(answer)}
            </div>

            ${resultHTML}

        </div>
    `;

    chatBox.appendChild(wrapper);

    scrollChat();

    updateAccuracy(results.length);
}


/* =========================================================
   CREATE RESULT CARDS
========================================================= */

function createResultsHTML(results) {

    if (!results || results.length === 0) {
        return "";
    }

    let html = "";

    results.forEach((item) => {

        html += `

            <div class="ai-result">

                <h4>
                    ${escapeHtml(
                        item.name || "Unknown"
                    )}
                </h4>

                ${
                    item.type
                    ? `
                    <p>
                        <strong>Type:</strong>
                        ${escapeHtml(item.type)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.location
                    ? `
                    <p>
                        <strong>Location:</strong>
                        ${escapeHtml(item.location)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.course
                    ? `
                    <p>
                        <strong>Course:</strong>
                        ${escapeHtml(item.course)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.duration
                    ? `
                    <p>
                        <strong>Duration:</strong>
                        ${escapeHtml(item.duration)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.fees
                    ? `
                    <p>
                        <strong>Fees:</strong>
                        ${escapeHtml(item.fees)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.eligibility
                    ? `
                    <p>
                        <strong>Eligibility:</strong>
                        ${escapeHtml(item.eligibility)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.category
                    ? `
                    <p>
                        <strong>Category:</strong>
                        ${escapeHtml(item.category)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.application_status
                    ? `
                    <p>
                        <strong>Status:</strong>
                        ${escapeHtml(
                            item.application_status
                        )}
                    </p>
                    `
                    : ""
                }

                ${
                    item.benefits
                    ? `
                    <p>
                        <strong>Benefits:</strong>
                        ${escapeHtml(item.benefits)}
                    </p>
                    `
                    : ""
                }

                ${
                    item.description
                    ? `
                    <p>
                        ${escapeHtml(
                            item.description
                        )}
                    </p>
                    `
                    : ""
                }

                ${
                    item.official_website
                    ? `
                    <a
                        class="website-link"
                        href="${safeUrl(
                            item.official_website
                        )}"
                        target="_blank"
                        rel="noopener noreferrer">

                        Visit Official Website →

                    </a>
                    `
                    : ""
                }

            </div>
        `;
    });

    return html;
}


/* =========================================================
   SHOW LOADING
========================================================= */

function showLoading() {

    if (!chatBox) {
        return;
    }

    const oldLoading =
        document.getElementById(
            "loading-message"
        );

    if (oldLoading) {
        oldLoading.remove();
    }

    const loading =
        document.createElement("div");

    loading.id =
        "loading-message";

    loading.className =
        "message bot-message";

    loading.innerHTML = `

        <div class="bot-avatar">
            ◉
        </div>

        <div class="message-content">

            <div class="message-name">
                EDUNOVA AI
            </div>

            <div class="loading">

                Thinking

                <span class="loading-dots">
                    <span>.</span>
                    <span>.</span>
                    <span>.</span>
                </span>

            </div>

        </div>
    `;

    chatBox.appendChild(loading);

    scrollChat();
}


/* =========================================================
   REMOVE LOADING
========================================================= */

function removeLoading() {

    const loading =
        document.getElementById(
            "loading-message"
        );

    if (loading) {
        loading.remove();
    }
}


/* =========================================================
   ASK AI
========================================================= */

async function askAI(question) {

    question =
        String(question || "").trim();

    if (!question) {
        return;
    }

    addUserMessage(question);

    if (chatInput) {
        chatInput.value = "";
    }

    showLoading();

    try {

        const language =
            languageSelect
            ? languageSelect.value
            : "English";

        const response =
            await fetch(
                `/api/assistant?q=${encodeURIComponent(question)}`
            );

        if (!response.ok) {

            throw new Error(
                "Server returned an error."
            );
        }

        const data =
            await response.json();

        removeLoading();

        let answer =
            data.answer ||
            "I couldn't find an answer.";

        if (language !== "English") {

            answer +=
                `\n\nLanguage selected: ${language}.`;
        }

        addAIMessage(
            answer,
            data.results || []
        );

    } catch (error) {

        console.error(
            "Assistant error:",
            error
        );

        removeLoading();

        addAIMessage(
            "Sorry, I could not connect to the EduNova server. Please make sure Flask is running."
        );
    }
}


/* =========================================================
   SEND BUTTON
========================================================= */

if (sendBtn && chatInput) {

    sendBtn.addEventListener(
        "click",
        () => {

            askAI(
                chatInput.value
            );

        }
    );
}


/* =========================================================
   ENTER KEY
========================================================= */

if (chatInput) {

    chatInput.addEventListener(
        "keydown",
        (event) => {

            if (
                event.key === "Enter" &&
                !event.shiftKey
            ) {

                event.preventDefault();

                askAI(
                    chatInput.value
                );
            }

        }
    );
}


/* =========================================================
   QUICK BUTTONS
========================================================= */

document
    .querySelectorAll(".quick-btn")
    .forEach((button) => {

        button.addEventListener(
            "click",
            () => {

                const question =
                    button.dataset.question;

                askAI(question);
            }
        );

    });


/* =========================================================
   THEME
========================================================= */

if (themeBtn) {

    themeBtn.addEventListener(
        "click",
        () => {

            document.body.classList.toggle(
                "light-mode"
            );

            const isLight =
                document.body.classList.contains(
                    "light-mode"
                );

            localStorage.setItem(
                "edunova-theme",
                isLight
                    ? "light"
                    : "dark"
            );

            themeBtn.textContent =
                isLight
                    ? "☾"
                    : "☀";
        }
    );
}


/* =========================================================
   LOAD THEME
========================================================= */

const savedTheme =
    localStorage.getItem(
        "edunova-theme"
    );

if (
    savedTheme === "light" &&
    document.body
) {

    document.body.classList.add(
        "light-mode"
    );

    if (themeBtn) {
        themeBtn.textContent = "☾";
    }
}


/* =========================================================
   LANGUAGE
========================================================= */

if (languageSelect) {

    languageSelect.addEventListener(
        "change",
        () => {

            console.log(
                "Selected language:",
                languageSelect.value
            );
        }
    );
}


/* =========================================================
   AUTHENTICATION
========================================================= */

function updateAuthUI(username = "") {
    if (authStatus) {
        authStatus.textContent = username ? `Signed in as: ${username}` : "Not signed in";
    }

    if (logoutBtn) {
        logoutBtn.classList.toggle("hidden", !username);
    }

    if (authUsername) {
        authUsername.value = username ? username : "";
    }
}

async function ensureAuthenticated() {
    try {
        const response = await fetch("/api/auth/me");
        if (!response.ok) {
            updateAuthUI();
            return false;
        }
        const data = await response.json();
        if (data.success && data.user && data.user.username) {
            updateAuthUI(data.user.username);
            return true;
        }
        updateAuthUI();
        return false;
    } catch (error) {
        updateAuthUI();
        return false;
    }
}

async function submitAuth(mode) {
    if (!authUsername || !authPassword) {
        return;
    }

    if (authForm) {
        authForm.setAttribute("novalidate", "true");
    }

    const username = authUsername.value.trim();
    const password = authPassword.value.trim();

    if (!username || !password) {
        showProfileStatus("Please enter both username and password.", "error");
        return;
    }

    if (password.length < 6) {
        showProfileStatus("Use a stronger password with at least 6 characters.", "error");
        return;
    }

    try {
        const response = await fetch(`/api/auth/${mode}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Authentication failed.");
        }

        authPassword.value = "";
        updateAuthUI(data.username || username);
        showProfileStatus(`Welcome, ${data.username || username}!`, "success");
        await loadStudentProfile();
    } catch (error) {
        console.error("Auth error:", error);
        showProfileStatus(error.message || "Authentication failed.", "error");
    }
}

async function logoutCurrentUser() {
    try {
        const response = await fetch("/api/auth/logout", { method: "POST" });
        const data = await response.json();
        if (response.ok && data.success) {
            updateAuthUI();
            showProfileStatus("You are signed out.", "info");
            return;
        }
        throw new Error(data.message || "Logout failed.");
    } catch (error) {
        console.error("Logout error:", error);
        showProfileStatus("Could not log out.", "error");
    }
}

if (registerBtn) {
    registerBtn.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();

        const currentPath = window.location.pathname;
        if (currentPath === "/" || currentPath === "/login") {
            window.location.href = "/register";
            return;
        }

        submitAuth("register");
    });
}

if (loginBtn) {
    loginBtn.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();

        const currentPath = window.location.pathname;
        if (currentPath === "/" || currentPath === "/register") {
            window.location.href = "/login";
            return;
        }

        submitAuth("login");
    });
}

if (logoutBtn) {
    logoutBtn.addEventListener("click", (event) => {
        event.preventDefault();
        event.stopPropagation();
        logoutCurrentUser();
    });
}

/* =========================================================
   STUDENT PROFILE
========================================================= */


/* =========================================================
   GET STUDENT PROFILE
========================================================= */

function getStudentProfile() {

    if (!profileForm) {

        return {
            education: "",
            marks: "",
            course: "",
            location: "",
            budget: "",
            interests: "",
            category: "General"
        };
    }

    const formData =
        new FormData(profileForm);

    return {

        education:
            formData.get("education") || "",

        gender:
            formData.get("gender") || "",

        marks:
            formData.get("marks") || "",

        course:
            formData.get("course") || "",

        location:
            formData.get("location") || "",

        budget:
            formData.get("budget") || "",

        interests:
            formData.get("interests") || "",

        scholarship_interest:
            formData.get("scholarship_interest") || "",

        exam_focus:
            formData.get("exam_focus") || "",

        category:
            formData.get("category") ||
            "General"
    };
}


/* =========================================================
   PROFILE STATUS
========================================================= */

const assessmentQuestions = [
    {
        id: 'logic',
        text: 'I enjoy solving logic, coding, and analytical problems.',
        options: ['Strongly agree', 'Agree', 'Neutral', 'Disagree'],
        weights: {
            strongly_agree: { technology: 3, science: 2 },
            agree: { technology: 2, science: 1 },
            neutral: { technology: 1, science: 1, business: 1 },
            disagree: { business: 1, law: 1 }
        }
    },
    {
        id: 'people',
        text: 'I like working with people, leadership, and communication.',
        options: ['Strongly agree', 'Agree', 'Neutral', 'Disagree'],
        weights: {
            strongly_agree: { business: 3, law: 2 },
            agree: { business: 2, law: 1 },
            neutral: { business: 1, law: 1, technology: 1 },
            disagree: { technology: 1, science: 1 }
        }
    },
    {
        id: 'creativity',
        text: 'I enjoy creative, visual, and design-based work.',
        options: ['Strongly agree', 'Agree', 'Neutral', 'Disagree'],
        weights: {
            strongly_agree: { design: 3 },
            agree: { design: 2, business: 1 },
            neutral: { design: 1, technology: 1 },
            disagree: { technology: 1, science: 1, law: 1 }
        }
    },
    {
        id: 'healthcare',
        text: 'I am interested in healthcare, biology, and helping people medically.',
        options: ['Strongly agree', 'Agree', 'Neutral', 'Disagree'],
        weights: {
            strongly_agree: { medical: 3, science: 2 },
            agree: { medical: 2, science: 1 },
            neutral: { science: 1, technology: 1 },
            disagree: { technology: 1, business: 1 }
        }
    },
    {
        id: 'structure',
        text: 'I prefer structured, rule-based systems and practical problem solving.',
        options: ['Strongly agree', 'Agree', 'Neutral', 'Disagree'],
        weights: {
            strongly_agree: { technology: 2, law: 2 },
            agree: { technology: 1, law: 1, science: 1 },
            neutral: { business: 1, design: 1 },
            disagree: { design: 1, medical: 1 }
        }
    }
];

function renderAssessmentQuestions() {
    if (!assessmentQuestionsEl) return;

    assessmentQuestionsEl.innerHTML = assessmentQuestions.map((question) => {
        const options = question.options.map((option, index) => {
            const value = index === 0 ? 'strongly_agree' : index === 1 ? 'agree' : index === 2 ? 'neutral' : 'disagree';
            return `
                <label class="assessment-option">
                    <input type="radio" name="${question.id}" value="${value}" checked="${index===2 ? 'checked' : ''}">
                    <span>${option}</span>
                </label>
            `;
        }).join('');

        return `
            <div class="assessment-question">
                <p>${question.text}</p>
                <div class="assessment-options">${options}</div>
            </div>
        `;
    }).join('');
}

function normalizeAnswer(value) {
    const mapping = {
        strongly_agree: 'strongly_agree',
        agree: 'agree',
        neutral: 'neutral',
        disagree: 'disagree'
    };
    return mapping[String(value || '').trim().toLowerCase()] || 'neutral';
}

function runAssessment() {
    const answers = {};
    assessmentQuestions.forEach((question) => {
        const selected = document.querySelector(`input[name="${question.id}"]:checked`);
        answers[question.id] = normalizeAnswer(selected ? selected.value : 'neutral');
    });

    const result = getCourseRecommendationFromAssessment(answers);
    const payload = {
        ...getStudentProfile(),
        assessment_result: result
    };

    localStorage.setItem('edunova-assessment-result', JSON.stringify(result));
    localStorage.setItem('edunova-student-profile', JSON.stringify(payload));
    updateStudentScorePanel(payload, result);

    if (assessmentResult) {
        assessmentResult.classList.remove('hidden');
        assessmentResult.innerHTML = `
            <h4>${result.recommended_course} is a strong fit</h4>
            <p><strong>Level:</strong> ${result.level}</p>
            <p><strong>Motivation:</strong> ${escapeHtml(result.motivation)}</p>
            <div class="assessment-breakdown">
                ${Object.entries(result.details).map(([key, value]) => `<span>${key}: ${value}</span>`).join('')}
            </div>
        `;
    }

    if (motivationBox) {
        motivationBox.textContent = result.motivation;
    }

    if (profileForm) {
        profileForm.dataset.assessment = JSON.stringify(result);
    }

    return result;
}

function showProfileStatus(
    message,
    type = "info"
) {

    if (!profileStatus) {
        return;
    }

    profileStatus.className =
        `profile-status ${type}`;

    profileStatus.textContent =
        message;
}


/* =========================================================
   SAVE STUDENT PROFILE
========================================================= */

async function saveStudentProfile() {

    const authenticated = await ensureAuthenticated();
    if (!authenticated) {
        showProfileStatus("Please register or log in before saving your personalized profile.", "error");
        if (authUsername) authUsername.focus();
        return;
    }

    if (!profileForm) {

        console.error(
            "Student profile form not found."
        );

        showProfileStatus(
            "Student profile form was not found.",
            "error"
        );

        return;
    }


    const profile =
        getStudentProfile();

    const savedAssessment = safeJsonParse(localStorage.getItem('edunova-assessment-result'), null);
    if (savedAssessment) {
        profile.assessment_result = savedAssessment;
    }

    /* -----------------------------------------
       VALIDATION
    ----------------------------------------- */

    if (!profile.education) {

        showProfileStatus(
            "Please select your education level.",
            "error"
        );

        return;
    }


    if (!profile.marks) {

        showProfileStatus(
            "Please enter your marks.",
            "error"
        );

        return;
    }


    if (!profile.course) {

        showProfileStatus(
            "Please select your preferred course.",
            "error"
        );

        return;
    }


    /* -----------------------------------------
       BUTTON LOADING
    ----------------------------------------- */

    if (saveProfileBtn) {

        saveProfileBtn.disabled = true;

        saveProfileBtn.innerHTML =
            "⏳ Saving Profile...";
    }


    try {

        /* -------------------------------------
           SEND PROFILE TO FLASK
        ------------------------------------- */

        const response =
            await fetch(
                "/api/profile",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify(profile)
                }
            );


        const data =
            await response.json();


        if (
            !response.ok ||
            !data.success
        ) {

            throw new Error(
                data.message ||
                "Unable to save profile."
            );
        }


        /* -------------------------------------
           SAVE LOCALLY
        ------------------------------------- */

        localStorage.setItem(
            "edunova-student-profile",
            JSON.stringify(profile)
        );

        if (profile.assessment_result) {
            localStorage.setItem('edunova-assessment-result', JSON.stringify(profile.assessment_result));
        }

        /* -------------------------------------
           SUCCESS MESSAGE
        ------------------------------------- */

        showProfileStatus(
            "✓ Student profile saved successfully.",
            "success"
        );


        /* -------------------------------------
           ENABLE RECOMMENDATIONS
        ------------------------------------- */

        if (recommendationBtn) {

            recommendationBtn.disabled =
                false;

            recommendationBtn.classList.add(
                "ready"
            );
        }


        /* -------------------------------------
           GET RECOMMENDATIONS
        ------------------------------------- */

        await getRecommendations();


    } catch (error) {

        console.error(
            "Profile save error:",
            error
        );


        /*
         * Even if the Flask profile endpoint
         * is not ready, keep the profile locally.
         */

        localStorage.setItem(
            "edunova-student-profile",
            JSON.stringify(profile)
        );


        showProfileStatus(
            "Profile saved locally. Flask profile API is not available yet.",
            "info"
        );


        if (recommendationBtn) {

            recommendationBtn.disabled =
                false;

            recommendationBtn.classList.add(
                "ready"
            );
        }

    } finally {

        if (saveProfileBtn) {

            saveProfileBtn.disabled = false;

            saveProfileBtn.innerHTML =
                "💾 Save Student Profile";
        }
    }
}


/* =========================================================
   GET PERSONALIZED RECOMMENDATIONS
========================================================= */

async function getRecommendations() {

    const authenticated = await ensureAuthenticated();
    if (!authenticated) {
        showProfileStatus("Please register or log in to get personalized recommendations.", "error");
        if (authUsername) authUsername.focus();
        return;
    }

    const profile =
        getStudentProfile();


    /* -----------------------------------------
       CHECK PROFILE
    ----------------------------------------- */

    if (
        !profile.education &&
        !profile.marks &&
        !profile.course &&
        !profile.location &&
        !profile.budget &&
        !profile.interests
    ) {

        showProfileStatus(
            "Please enter your student profile first.",
            "error"
        );

        addAIMessage(
            "Please enter some student profile information first. I need details such as your education level, marks, preferred course, location, budget or interests."
        );

        return;
    }


    /* -----------------------------------------
       SAVE LOCALLY
    ----------------------------------------- */

    localStorage.setItem(
        "edunova-student-profile",
        JSON.stringify(profile)
    );


    /* -----------------------------------------
       SHOW CHAT MESSAGE
    ----------------------------------------- */

    addUserMessage(
        "Give me personalized college and course recommendations based on my student profile."
    );


    showLoading();


    try {

        /* -------------------------------------
           SEND PROFILE TO RECOMMENDATION API
        ------------------------------------- */

        if (profile.assessment_result) {
            localStorage.setItem('edunova-assessment-result', JSON.stringify(profile.assessment_result));
        }

        const response =
            await fetch(
                "/api/recommendations",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify(profile)
                }
            );


        const data =
            await response.json();


        if (
            !response.ok ||
            !data.success
        ) {

            throw new Error(
                data.message ||
                "Could not generate recommendations."
            );
        }


        removeLoading();


        /* -------------------------------------
           SHOW RESULTS IN CHAT
        ------------------------------------- */

        addAIMessage(
            data.answer ||
            "Here are the recommendations based on your student profile.",

            data.results || []
        );


        /* -------------------------------------
           SHOW RESULTS IN PROFILE PANEL
        ------------------------------------- */

        renderRecommendations(
            data.results || []
        );

        updateShortlistHistory(data.results || []);

        if (data.assessment_result && motivationBox) {
            motivationBox.textContent = data.assessment_result.motivation;
        }
        updateStudentScorePanel(profile, data.assessment_result || safeJsonParse(localStorage.getItem('edunova-assessment-result'), null));

    } catch (error) {

        console.error(
            "Recommendation error:",
            error
        );


        removeLoading();


        /*
         * IMPORTANT:
         * If the Flask recommendation endpoint
         * is not implemented yet, we show a useful
         * profile summary instead of crashing.
         */

        const recommendationMessage =

`I have received your student profile.

Education Level: ${profile.education || "Not provided"}

Marks: ${profile.marks || "Not provided"}

Preferred Course: ${profile.course || "Not provided"}

Preferred Location: ${profile.location || "Not provided"}

Budget: ${profile.budget || "Not provided"}

Interests: ${profile.interests || "Not provided"}

Your profile is ready for personalized recommendations. Connect the Flask /api/recommendations endpoint to generate college matches.`;


        addAIMessage(
            recommendationMessage
        );


        if (recommendationResults) {

            recommendationResults.innerHTML = `

                <div class="recommendation-empty">

                    <div class="empty-icon">
                        🤖
                    </div>

                    <h3>
                        Recommendation engine ready
                    </h3>

                    <p>
                        Your student profile has been
                        saved successfully.
                    </p>

                    <p>
                        The Flask recommendation API
                        still needs to return college
                        matches.
                    </p>

                </div>
            `;
        }
    }
}


/* =========================================================
   RENDER RECOMMENDATIONS
========================================================= */

function renderRecommendations(results) {

    if (!recommendationResults) {
        return;
    }


    if (
        !results ||
        results.length === 0
    ) {

        recommendationResults.innerHTML = `

            <div class="recommendation-empty">

                <div class="empty-icon">
                    🔍
                </div>

                <h3>
                    No strong matches found
                </h3>

                <p>
                    Try changing your preferred
                    course, location or budget.
                </p>

            </div>
        `;

        return;
    }


    updateShortlistHistory(results);

    let html = `

        <div class="recommendation-heading">

            <div>

                <span class="section-label">
                    EDUNOVA MATCH ENGINE
                </span>

                <h2>
                    🎓 Recommended For You
                </h2>

                <p>
                    Based on your student profile,
                    here are your strongest matches.
                </p>

            </div>

            <div class="recommendation-count">
                ${results.length} MATCHES
            </div>

        </div>

        <div class="recommendation-grid">
    `;


    results.forEach(
        (college, index) => {

            const reasons =
                college.reasons || [];
            const explanation =
                college.explanation ||
                "This recommendation matches your profile well.";

            let reasonsHTML = "";


            reasons
                .slice(0, 4)
                .forEach(
                    (reason) => {

                        reasonsHTML += `

                            <li>
                                ✓
                                ${escapeHtml(reason)}
                            </li>
                        `;
                    }
                );


            html += `

                <div
                    class="recommendation-card"
                    data-score="${escapeHtml(
                        college.score || 0
                    )}"
                >

                    <!-- CARD TOP -->

                    <div class="recommendation-card-top">

                        <div class="college-rank">

                            #${index + 1}

                        </div>

                        <div class="match-score">

                            <span>
                                MATCH
                            </span>

                            <strong>
                                ${escapeHtml(
                                    college.match || "—"
                                )}
                            </strong>

                        </div>

                    </div>


                    <!-- COLLEGE NAME -->

                    <h3 class="college-name">

                        ${escapeHtml(
                            college.name ||
                            "College"
                        )}

                    </h3>


                    <div class="college-type">

                        ${escapeHtml(
                            college.type ||
                            "Institution"
                        )}

                    </div>


                    <!-- DETAILS -->

                    <div class="college-details">

                        ${
                            college.location
                            ? `
                            <div class="college-detail">

                                <span>
                                    📍
                                </span>

                                <div>

                                    <small>
                                        LOCATION
                                    </small>

                                    <strong>
                                        ${escapeHtml(
                                            college.location
                                        )}
                                    </strong>

                                </div>

                            </div>
                            `
                            : ""
                        }


                        ${
                            college.course
                            ? `
                            <div class="college-detail">

                                <span>
                                    🎓
                                </span>

                                <div>

                                    <small>
                                        COURSE
                                    </small>

                                    <strong>
                                        ${escapeHtml(
                                            college.course
                                        )}
                                    </strong>

                                </div>

                            </div>
                            `
                            : ""
                        }


                        ${
                            college.fees
                            ? `
                            <div class="college-detail">

                                <span>
                                    💰
                                </span>

                                <div>

                                    <small>
                                        EST. FEES
                                    </small>

                                    <strong>
                                        ${escapeHtml(
                                            college.fees
                                        )}
                                    </strong>

                                </div>

                            </div>
                            `
                            : ""
                        }


                        ${
                            college.eligibility
                            ? `
                            <div class="college-detail">

                                <span>
                                    📊
                                </span>

                                <div>

                                    <small>
                                        ELIGIBILITY
                                    </small>

                                    <strong>
                                        ${escapeHtml(
                                            college.eligibility
                                        )}
                                    </strong>

                                </div>

                            </div>
                            `
                            : ""
                        }

                    </div>


                    <!-- WHY THIS MATCH -->

                    ${
                        reasons.length > 0
                        ? `

                        <div class="match-reasons">

                            <h4>
                                WHY THIS MATCH
                            </h4>

                            <ul>
                                ${reasonsHTML}
                            </ul>

                        </div>

                        `
                        : ""
                    }

                    <div class="entrance-info">
                        <strong>
                            AI explanation:
                        </strong>
                        ${escapeHtml(explanation)}
                    </div>


                    <!-- ENTRANCE -->

                    ${
                        college.entrance
                        ? `

                        <div class="entrance-info">

                            <strong>
                                Entrance:
                            </strong>

                            ${escapeHtml(
                                college.entrance
                            )}

                        </div>

                        `
                        : ""
                    }


                    <!-- WEBSITE -->

                    ${
                        college.official_website
                        ? `

                        <a
                            class="recommendation-link"
                            href="${safeUrl(
                                college.official_website
                            )}"
                            target="_blank"
                            rel="noopener noreferrer"
                        >

                            View Official Website
                            →

                        </a>

                        `
                        : ""
                    }

                </div>
            `;
        }
    );


    html += `
        </div>
    `;


    recommendationResults.innerHTML =
        html;
}


/* =========================================================
   PROFILE BUTTON
========================================================= */

if (saveProfileBtn) {

    saveProfileBtn.addEventListener(
        "click",
        (event) => {
            event.preventDefault();
            event.stopPropagation();
            saveStudentProfile();
        }
    );
}


/* =========================================================
   RECOMMENDATION BUTTON
========================================================= */

if (recommendationBtn) {

    recommendationBtn.addEventListener(
        "click",
        (event) => {
            event.preventDefault();
            event.stopPropagation();
            getRecommendations();
        }
    );
}


/* =========================================================
   PROFILE FORM SUBMIT
========================================================= */

if (profileForm) {

    profileForm.addEventListener(
        "submit",
        (event) => {

            event.preventDefault();
            event.stopPropagation();
            saveStudentProfile();

        }
    );
}

if (assessmentBtn) {
    assessmentBtn.addEventListener('click', () => {
        const result = runAssessment();
        const profile = getStudentProfile();
        profile.assessment_result = result;
        localStorage.setItem('edunova-student-profile', JSON.stringify(profile));
        saveStudentProfile();
    });
}

function safeJsonParse(value, fallback = null) {
    try {
        if (value === null || value === undefined || value === '') {
            return fallback;
        }
        const parsed = JSON.parse(value);
        return parsed === undefined ? fallback : parsed;
    } catch (error) {
        return fallback;
    }
}

function updateStudentScorePanel(profile = null, assessment = null) {
    const scoreValue = Number(assessment && assessment.score !== undefined ? assessment.score : (profile && profile.marks !== undefined ? profile.marks : 0));
    const levelText = assessment && assessment.level ? assessment.level : (profile && profile.marks ? 'Ready for review' : 'Profile pending');
    const courseText = profile && profile.course ? profile.course : 'Not set';
    const marksText = profile && profile.marks !== undefined && profile.marks !== null && profile.marks !== '' ? `${Number(profile.marks).toFixed(0)}%` : '--';

    if (studentScoreBadge) {
        if (assessment && typeof assessment.score === 'number') {
            const percentage = Math.min(100, Math.max(0, Math.round(assessment.score)));
            studentScoreBadge.textContent = `${percentage}%`;
        } else if (profile && profile.marks !== undefined && profile.marks !== null && profile.marks !== '') {
            const baseValue = Math.min(100, Math.max(0, Number(profile.marks)));
            studentScoreBadge.textContent = `${Math.round(baseValue)}%`;
        } else {
            studentScoreBadge.textContent = '--';
        }
    }

    if (studentScoreLevel) {
        studentScoreLevel.textContent = assessment && assessment.level ? assessment.level : (profile && profile.marks ? 'Profile ready' : 'Profile pending');
    }

    if (scoreMarks) {
        scoreMarks.textContent = marksText;
    }

    if (scoreCourse) {
        scoreCourse.textContent = courseText;
    }

    if (scoreFit) {
        scoreFit.textContent = assessment && assessment.recommended_course ? assessment.recommended_course : 'Awaiting assessment';
    }

    if (studentScoreMessage) {
        if (assessment && assessment.motivation) {
            studentScoreMessage.textContent = assessment.motivation;
        } else if (profile && profile.course) {
            studentScoreMessage.textContent = `Profile ready for ${profile.course}. Finish the assessment to activate a personalized direction.`;
        } else {
            studentScoreMessage.textContent = 'Complete your profile to unlock your fit score and personalized guidance.';
        }
    }

    if (studentScoreBadge && studentScoreBadge.textContent === '--') {
        studentScoreBadge.style.opacity = '0.75';
    } else if (studentScoreBadge) {
        studentScoreBadge.style.opacity = '1';
    }
}

function updateShortlistHistory(results) {
    if (!historyList) return;
    const shortlist = Array.isArray(results) ? results.slice(0, 4).map(item => item.name) : [];
    if (!shortlist.length) {
        historyList.innerHTML = '<li>No saved shortlist yet.</li>';
        return;
    }
    historyList.innerHTML = shortlist.map(item => `<li>${escapeHtml(item)}</li>`).join('');
    localStorage.setItem('edunova-shortlist-history', JSON.stringify(shortlist));
}

if (exportShortlistBtn) {
    exportShortlistBtn.addEventListener('click', () => {
        const shortlist = JSON.parse(localStorage.getItem('edunova-shortlist-history') || '[]');
        if (!shortlist.length) {
            showProfileStatus('No shortlist available to download yet.', 'info');
            return;
        }
        const blob = new Blob([shortlist.map((item, index) => `${index + 1}. ${item}`).join('\n')], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = 'edunova-shortlist.txt';
        link.click();
        URL.revokeObjectURL(url);
    });
}


/* =========================================================
   LOAD SAVED PROFILE
========================================================= */

async function getCourseRecommendationFromAssessment(answers) {
    const categoryScores = { technology: 0, business: 0, design: 0, science: 0, medical: 0, law: 0 };
    const mapping = {
        technology: 'BCA',
        business: 'BBA',
        design: 'B.Des',
        science: 'B.Sc',
        medical: 'MBBS',
        law: 'LLB'
    };
    const motivational = {
        technology: 'Your answers suggest a strong logic and problem-solving mindset. A technology-focused program like BCA can help you build a future in coding, software, digital systems, and innovation.',
        business: 'Your answers suggest leadership, communication, and planning skills. A business path like BBA can help you grow in management, marketing, and entrepreneurship.',
        design: 'Your answers point toward creativity and visual thinking. A design path like B.Des can channel your imagination into a career in graphic design, UX, fashion, or product design.',
        science: 'Your answers indicate analytical curiosity and interest in structured problem solving. A science course like B.Sc can open doors in data, research, labs, and applied sciences.',
        medical: 'Your answers show interest in healthcare and helping people. A medical path like MBBS may be a strong fit if you want a career built around science, patient care, and service.',
        law: 'Your answers suggest a preference for structure, reasoning, and communication. A law path like LLB can support careers in justice, governance, and advocacy.'
    };

    assessmentQuestions.forEach((question) => {
        const answer = normalizeAnswer(answers[question.id]);
        const weights = question.weights || {};
        const selected = weights[answer] || {};
        Object.entries(selected).forEach(([key, value]) => {
            categoryScores[key] = (categoryScores[key] || 0) + value;
        });
    });

    const recommendedKey = Object.entries(categoryScores).sort((a, b) => b[1] - a[1])[0][0];
    const score = Object.values(categoryScores).reduce((a, b) => a + b, 0);
    const level = score >= 18 ? 'Advanced' : score >= 10 ? 'Intermediate' : 'Beginner';

    return {
        score,
        level,
        recommended_course: mapping[recommendedKey] || 'BCA',
        motivation: motivational[recommendedKey] || 'Explore a path that matches your strengths and interests while keeping your options open.',
        details: categoryScores
    };
}

async function loadStudentProfile() {

    if (!profileForm) {
        return;
    }


    const savedAssessment = safeJsonParse(localStorage.getItem('edunova-assessment-result'), null);
    if (savedAssessment && motivationBox) {
        motivationBox.textContent = savedAssessment.motivation;
        if (assessmentResult) {
            assessmentResult.classList.remove('hidden');
            assessmentResult.innerHTML = `
                <h4>${savedAssessment.recommended_course} is a strong fit</h4>
                <p><strong>Level:</strong> ${savedAssessment.level}</p>
                <p><strong>Motivation:</strong> ${escapeHtml(savedAssessment.motivation)}</p>
            `;
        }
    }

    const savedProfile = safeJsonParse(localStorage.getItem('edunova-student-profile'), null);
    if (savedProfile) {
        updateStudentScorePanel(savedProfile, savedAssessment);
    }

    /* -----------------------------------------
       FIRST TRY FLASK
    ----------------------------------------- */

    try {

        const response =
            await fetch(
                "/api/profile"
            );


        if (response.ok) {

            const data =
                await response.json();


            if (
                data.success &&
                data.profile
            ) {

                populateProfileForm(
                    data.profile
                );
                updateStudentScorePanel(data.profile, data.profile.assessment_result || safeJsonParse(localStorage.getItem('edunova-assessment-result'), null));

                enableRecommendationButton();

                return;
            }
        }

    } catch (error) {

        console.log(
            "Flask profile unavailable."
        );
    }


    /* -----------------------------------------
       FALLBACK TO LOCAL STORAGE
    ----------------------------------------- */

    try {

        const saved =
            localStorage.getItem(
                "edunova-student-profile"
            );


        if (saved) {

            const profile =
                JSON.parse(saved);


            populateProfileForm(
                profile
            );


            enableRecommendationButton();
        }

    } catch (error) {

        console.error(
            "Could not load local profile:",
            error
        );
    }
}


/* =========================================================
   POPULATE PROFILE FORM
========================================================= */

function populateProfileForm(profile) {

    if (!profileForm || !profile) {
        return;
    }


    const fields = {

        education:
            profile.education || "",

        gender:
            profile.gender || "",

        marks:
            profile.marks || "",

        course:
            profile.course || "",

        location:
            profile.location || "",

        budget:
            profile.budget || "",

        interests:
            profile.interests || "",

        scholarship_interest:
            profile.scholarship_interest || "",

        exam_focus:
            profile.exam_focus || "",

        category:
            profile.category ||
            "General"
    };


    Object.keys(fields)
        .forEach(
            (name) => {

                const field =
                    profileForm.elements[name];


                if (field) {

                    field.value =
                        fields[name];
                }

            }
        );
}


/* =========================================================
   ENABLE RECOMMENDATION BUTTON
========================================================= */

function enableRecommendationButton() {

    if (!recommendationBtn) {
        return;
    }

    recommendationBtn.disabled =
        false;

    recommendationBtn.classList.add(
        "ready"
    );
}


/* =========================================================
   MICROPHONE / SPEECH
========================================================= */

let recognition = null;


if (
    "SpeechRecognition" in window ||
    "webkitSpeechRecognition" in window
) {

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;


    recognition =
        new SpeechRecognition();


    recognition.continuous =
        false;


    recognition.interimResults =
        false;


    recognition.lang =
        "en-IN";


    recognition.onstart =
        () => {

            if (micBtn) {
                micBtn.textContent =
                    "🔴";
            }
        };


    recognition.onend =
        () => {

            if (micBtn) {
                micBtn.textContent =
                    "🎙";
            }
        };


    recognition.onresult =
        (event) => {

            const transcript =
                event.results[0][0]
                    .transcript;


            if (chatInput) {

                chatInput.value =
                    transcript;

                chatInput.focus();
            }
        };


    recognition.onerror =
        (event) => {

            console.error(
                "Speech recognition error:",
                event.error
            );


            if (micBtn) {
                micBtn.textContent =
                    "🎙";
            }
        };


    if (micBtn) {

        micBtn.addEventListener(
            "click",
            () => {

                const language =
                    languageSelect
                    ? languageSelect.value
                    : "English";


                const languageCodes = {

                    "English":
                        "en-IN",

                    "Hindi":
                        "hi-IN",

                    "Kannada":
                        "kn-IN",

                    "Tamil":
                        "ta-IN",

                    "Telugu":
                        "te-IN",

                    "Malayalam":
                        "ml-IN",

                    "Bengali":
                        "bn-IN",

                    "Marathi":
                        "mr-IN"
                };


                recognition.lang =
                    languageCodes[
                        language
                    ] || "en-IN";


                try {

                    recognition.start();

                } catch (error) {

                    console.log(
                        "Speech recognition already running."
                    );
                }
            }
        );
    }

} else {

    if (micBtn) {

        micBtn.addEventListener(
            "click",
            () => {

                alert(
                    "Voice input is not supported in this browser. Try Google Chrome or Microsoft Edge."
                );

            }
        );
    }
}


/* =========================================================
   FLOATING AI BUTTON
========================================================= */

if (floatingAI) {
    floatingAI.innerHTML = "<span>💬</span>";
    floatingAI.setAttribute("aria-label", "Open chat assistant");

    floatingAI.addEventListener("click", () => {
        const target = document.querySelector(".chat-wrapper") || chatBox;

        if (target) {
            target.scrollIntoView({
                behavior: "smooth",
                block: "center"
            });
        }

        if (chatInput) {
            setTimeout(() => chatInput.focus(), 250);
        }
    });
}


/* =========================================================
   SEARCH PANEL
========================================================= */

function openSearchPanel() {

    if (!searchPanel) {
        return;
    }

    searchPanel.classList.remove(
        "hidden"
    );
}


function closeSearchPanel() {

    if (!searchPanel) {
        return;
    }

    searchPanel.classList.add(
        "hidden"
    );
}


if (closeSearch) {

    closeSearch.addEventListener(
        "click",
        closeSearchPanel
    );
}


/* =========================================================
   SEARCH DATABASE
========================================================= */

async function searchDatabase(query) {

    query =
        String(query || "").trim();


    if (!query) {
        return;
    }


    if (!searchResults) {
        return;
    }


    openSearchPanel();


    searchResults.innerHTML = `

        <div class="loading">

            Searching EduNova database...

            <span class="loading-dots">

                <span>.</span>
                <span>.</span>
                <span>.</span>

            </span>

        </div>
    `;


    try {

        const response =
            await fetch(
                `/api/search?q=${encodeURIComponent(query)}`
            );


        if (!response.ok) {

            throw new Error(
                "Search request failed."
            );
        }


        const data =
            await response.json();


        if (
            !data ||
            data.length === 0
        ) {

            searchResults.innerHTML = `

                <div class="ai-result">

                    <h4>
                        No results found
                    </h4>

                    <p>
                        Try another course,
                        college, location,
                        exam or scholarship.
                    </p>

                </div>
            `;

            return;
        }


        searchResults.innerHTML =
            createResultsHTML(data);


    } catch (error) {

        console.error(
            "Search error:",
            error
        );


        searchResults.innerHTML = `

            <div class="ai-result">

                <h4>
                    Search error
                </h4>

                <p>
                    Unable to search the
                    EduNova database.
                </p>

            </div>
        `;
    }
}


/* =========================================================
   ACCURACY
========================================================= */

function updateAccuracy(
    resultCount
) {

    if (
        !accuracyProgress ||
        !accuracyValue
    ) {
        return;
    }


    let percentage =
        72;


    if (
        resultCount >= 1
    ) {

        percentage =
            86;
    }


    if (
        resultCount >= 5
    ) {

        percentage =
            94;
    }


    accuracyProgress.style.width =
        `${percentage}%`;


    accuracyValue.textContent =
        `${percentage}%`;
}


/* =========================================================
   SCROLL CHAT
========================================================= */

function scrollChat() {

    if (!chatBox) {
        return;
    }


    requestAnimationFrame(
        () => {

            chatBox.scrollTo({

                top:
                    chatBox.scrollHeight,

                behavior:
                    "smooth"
            });

        }
    );
}


/* =========================================================
   HTML ESCAPE
========================================================= */

function escapeHtml(value) {

    if (
        value === null ||
        value === undefined
    ) {

        return "";
    }


    return String(value)

        .replace(
            /&/g,
            "&amp;"
        )

        .replace(
            /</g,
            "&lt;"
        )

        .replace(
            />/g,
            "&gt;"
        )

        .replace(
            /"/g,
            "&quot;"
        )

        .replace(
            /'/g,
            "&#039;"
        );
}


/* =========================================================
   SAFE URL
========================================================= */

function safeUrl(url) {

    if (!url) {
        return "#";
    }


    try {

        const parsed =
            new URL(url);


        if (
            parsed.protocol === "http:" ||
            parsed.protocol === "https:"
        ) {

            return escapeHtml(
                parsed.href
            );
        }

    } catch (error) {

        return "#";
    }


    return "#";
}


/* =========================================================
   INITIALIZATION
========================================================= */

loadStudentProfile();


console.log(
    "EduNova AI interface loaded successfully."
);