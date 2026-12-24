
/* ==========================================================
   FLOWMIND AI - COMPLETE JAVASCRIPT
   HTML: templates/index.html
   CSS: static/style.css
   Backend: Flask app.py
========================================================== */


/* ==========================================================
   1. APPLICATION STATE
========================================================== */

const STORAGE_KEY = "flowmind_chats";

let conversations = [];
let currentChatId = null;
let currentUser = null;
let isSending = false;

const $ = (id) => document.getElementById(id);

const userInput = $("userInput");
const sendButton = $("sendButton");
const chatArea = $("chatArea");
const welcome = $("welcome");
const historyList = $("historyList");
const historySearch = $("historySearch");
const fileInput = $("file");
const uploadStatus = $("uploadStatus");
const documentList = $("documentList");
const authModal = $("authModal");
const authCard = $("authCard");
const loginForm = $("loginForm");
const authError = $("authError");
const sidebarAuthButton = $("sidebarAuthButton");
const topLoginButton = $("topLoginButton");


/* ==========================================================
   2. LOCAL STORAGE
========================================================== */

function loadSavedChats() {
    try {
        const saved = JSON.parse(
            localStorage.getItem(STORAGE_KEY) || "[]"
        );

        conversations = Array.isArray(saved) ? saved : [];
    } catch (error) {
        console.error("Chat history error:", error);
        conversations = [];
    }
}

function saveChats() {
    try {
        localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify(conversations)
        );
    } catch (error) {
        console.error("Unable to save chats:", error);
    }
}


/* ==========================================================
   3. API HELPER
========================================================== */

async function requestJSON(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options,
        headers: {
            ...(options.body instanceof FormData
                ? {}
                : { "Content-Type": "application/json" }),
            ...(options.headers || {})
        }
    });

    let data = {};

    try {
        data = await response.json();
    } catch {
        data = {};
    }

    if (!response.ok) {
        throw new Error(
            data.error ||
            data.message ||
            "Something went wrong. Please try again."
        );
    }

    return data;
}


/* ==========================================================
   4. CHAT HELPERS
========================================================== */

function createChat() {
    return {
        id: Date.now().toString() + Math.random().toString(16).slice(2),
        title: "New Chat",
        messages: [],
        createdAt: new Date().toISOString()
    };
}

function getCurrentChat() {
    return conversations.find(
        chat => chat.id === currentChatId
    );
}

function updateChatTitle(chat) {
    if (!chat || chat.messages.length === 0) return;

    const firstUserMessage = chat.messages.find(
        message => message.role === "user"
    );

    if (firstUserMessage) {
        chat.title = firstUserMessage.content
            .trim()
            .slice(0, 35) || "New Chat";
    }
}


/* ==========================================================
   5. NEW CHAT
========================================================== */

function newChat() {
    if (isSending) return;

    const chat = createChat();

    conversations.unshift(chat);
    currentChatId = chat.id;

    saveChats();
    renderHistory();
    renderMessages();

    if (userInput) {
        userInput.value = "";
        userInput.focus();
    }

    if (uploadStatus) {
        uploadStatus.textContent = "";
    }
}


/* ==========================================================
   6. RENDER CHAT HISTORY
========================================================== */

function renderHistory() {
    if (!historyList) return;

    historyList.innerHTML = "";

    const searchTerm = historySearch
        ? historySearch.value.toLowerCase().trim()
        : "";

    const filteredChats = conversations.filter(chat =>
        (chat.title || "New Chat")
            .toLowerCase()
            .includes(searchTerm)
    );

    if (filteredChats.length === 0) {
        historyList.innerHTML = `
            <div class="empty-state">
                No conversations yet.
            </div>
        `;
        return;
    }

    filteredChats.forEach(chat => {
        const item = document.createElement("div");

        item.className = "history-item";

        if (chat.id === currentChatId) {
            item.classList.add("active");
        }

        const title = document.createElement("span");
        title.className = "history-title";
        title.textContent = chat.title || "New Chat";

        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.className = "delete-chat";
        deleteButton.textContent = "×";
        deleteButton.title = "Delete conversation";

        deleteButton.addEventListener("click", event => {
            event.stopPropagation();
            deleteChat(chat.id);
        });

        item.appendChild(title);
        item.appendChild(deleteButton);

        item.addEventListener("click", () => {
            openChat(chat.id);
        });

        historyList.appendChild(item);
    });
}


/* ==========================================================
   7. OPEN CHAT
========================================================== */

function openChat(chatId) {
    const chat = conversations.find(
        item => item.id === chatId
    );

    if (!chat) return;

    currentChatId = chatId;

    renderHistory();
    renderMessages();
}


/* ==========================================================
   8. DELETE CHAT
========================================================== */

function deleteChat(chatId) {
    conversations = conversations.filter(
        chat => chat.id !== chatId
    );

    if (currentChatId === chatId) {
        currentChatId = null;
    }

    saveChats();
    renderHistory();

    if (currentChatId) {
        renderMessages();
    } else {
        chatArea.innerHTML = "";
        chatArea.appendChild(welcome);
    }
}


/* ==========================================================
   9. ADD MESSAGE
========================================================== */

function addMessage(role, content) {
    const chat = getCurrentChat();

    if (!chat) return;

    chat.messages.push({
        role,
        content: String(content),
        timestamp: new Date().toISOString()
    });

    updateChatTitle(chat);
    saveChats();
    renderHistory();
    renderMessages();
}


/* ==========================================================
   10. RENDER MESSAGES
========================================================== */

function renderMessages() {
    if (!chatArea) return;

    chatArea.innerHTML = "";

    const chat = getCurrentChat();

    if (!chat || chat.messages.length === 0) {
        chatArea.appendChild(welcome);
        return;
    }

    chat.messages.forEach(message => {
        const messageElement = document.createElement("div");

        messageElement.className =
            "message " +
            (message.role === "user"
                ? "user-message"
                : "assistant-message");

        const content = document.createElement("div");
        content.className = "message-content";

        // Use textContent to safely display messages.
        content.textContent = message.content;

        messageElement.appendChild(content);
        chatArea.appendChild(messageElement);
    });

    chatArea.scrollTop = chatArea.scrollHeight;
}


/* ==========================================================
   11. TYPING INDICATOR
========================================================== */

function showTyping() {
    hideTyping();

    const typing = document.createElement("div");

    typing.id = "typingIndicator";
    typing.className = "message assistant-message";

    const content = document.createElement("div");
    content.className = "message-content";
    content.textContent = "FlowMind AI is thinking...";

    typing.appendChild(content);
    chatArea.appendChild(typing);

    chatArea.scrollTop = chatArea.scrollHeight;
}

function hideTyping() {
    const typing = $("typingIndicator");

    if (typing) {
        typing.remove();
    }
}


/* ==========================================================
   12. SEND MESSAGE
========================================================== */

async function sendMessage() {
    if (isSending) return;

    const message = userInput.value.trim();

    if (!message) return;

    if (!currentUser) {
        openAuth();
        return;
    }

    if (!currentChatId) {
        const chat = createChat();
        conversations.unshift(chat);
        currentChatId = chat.id;
    }

    isSending = true;
    sendButton.disabled = true;

    userInput.value = "";

    addMessage("user", message);
    showTyping();

    try {
        const data = await requestJSON("/api/chat", {
            method: "POST",
            body: JSON.stringify({
                message: message
            })
        });

        hideTyping();

        if (!data.answer) {
            throw new Error(
                data.error || "No answer received from FlowMind AI."
            );
        }

        addMessage("assistant", data.answer);

    } catch (error) {
        hideTyping();

        addMessage(
            "assistant",
            "Sorry, I couldn't process your question. " +
            error.message
        );

        console.error("Chat error:", error);

    } finally {
        isSending = false;
        sendButton.disabled = false;
        userInput.focus();
    }
}


/* ==========================================================
   13. LOGIN MODAL
========================================================== */

function openAuth() {
    if (!authModal) return;

    authModal.style.display = "flex";
    clearAuthError();
}

function closeAuth() {
    if (!authModal) return;

    authModal.style.display = "none";
    clearAuthError();
}

function showAuthError(message) {
    if (authError) {
        authError.textContent = message;
    }
}

function clearAuthError() {
    if (authError) {
        authError.textContent = "";
    }
}


/* ==========================================================
   14. SIGNUP FORM
========================================================== */

function showSignup() {
    if (!loginForm) return;

    clearAuthError();

    loginForm.innerHTML = `
        <input
            type="text"
            id="signupName"
            class="auth-input"
            placeholder="Full name"
            autocomplete="name"
            required
        >

        <input
            type="email"
            id="signupEmail"
            class="auth-input"
            placeholder="Email address"
            autocomplete="email"
            required
        >

        <input
            type="password"
            id="signupPassword"
            class="auth-input"
            placeholder="Create password"
            autocomplete="new-password"
            required
        >

        <button type="submit" class="auth-submit">
            Create account
        </button>
    `;

    loginForm.onsubmit = handleSignup;

    const authSwitch = $("authSwitch");

    if (authSwitch) {
        authSwitch.innerHTML = `
            Already have an account?
            <a class="auth-link" onclick="showLogin()">
                Login
            </a>
        `;
    }

    const description = document.querySelector(
        ".auth-description"
    );

    if (description) {
        description.textContent =
            "Create your FlowMind AI account.";
    }
}


/* ==========================================================
   15. LOGIN FORM
========================================================== */

function showLogin() {
    if (!loginForm) return;

    clearAuthError();

    loginForm.innerHTML = `
        <input
            type="email"
            id="loginEmail"
            class="auth-input"
            placeholder="Email address"
            autocomplete="email"
            required
        >

        <input
            type="password"
            id="loginPassword"
            class="auth-input"
            placeholder="Password"
            autocomplete="current-password"
            required
        >

        <button type="submit" class="auth-submit">
            Continue with email
        </button>
    `;

    loginForm.onsubmit = handleLogin;

    const authSwitch = $("authSwitch");

    if (authSwitch) {
        authSwitch.innerHTML = `
            Don't have an account?
            <a class="auth-link" onclick="showSignup()">
                Sign up
            </a>
        `;
    }

    const description = document.querySelector(
        ".auth-description"
    );

    if (description) {
        description.textContent =
            "Log in or create an account to continue.";
    }
}


/* ==========================================================
   16. HANDLE LOGIN
========================================================== */

async function handleLogin(event) {
    event.preventDefault();

    clearAuthError();

    const email = $("loginEmail").value.trim();
    const password = $("loginPassword").value;

    const button = loginForm.querySelector(
        ".auth-submit"
    );

    button.disabled = true;
    button.textContent = "Logging in...";

    try {
        const data = await requestJSON("/api/login", {
            method: "POST",
            body: JSON.stringify({
                email,
                password
            })
        });

        currentUser = data.user || data;

        updateAuthUI();
        closeAuth();

        await loadDocuments();

    } catch (error) {
        showAuthError(error.message);

    } finally {
        button.disabled = false;
        button.textContent = "Continue with email";
    }
}


/* ==========================================================
   17. HANDLE SIGNUP
========================================================== */

async function handleSignup(event) {
    event.preventDefault();

    clearAuthError();

    const name = $("signupName").value.trim();
    const email = $("signupEmail").value.trim();
    const password = $("signupPassword").value;

    const button = loginForm.querySelector(
        ".auth-submit"
    );

    button.disabled = true;
    button.textContent = "Creating account...";

    try {
        const data = await requestJSON("/api/signup", {
            method: "POST",
            body: JSON.stringify({
                name,
                email,
                password
            })
        });

        currentUser = data.user || data;

        updateAuthUI();
        closeAuth();

        await loadDocuments();

    } catch (error) {
        showAuthError(error.message);

    } finally {
        button.disabled = false;
        button.textContent = "Create account";
    }
}


/* ==========================================================
   18. PROFILE / SIDEBAR LOGIN UI
========================================================== */

function getUserInitials(name) {
    const cleanName = (name || "Hariharan").trim();

    if (cleanName.toLowerCase() === "hariharan") {
        return "HH";
    }

    const words = cleanName.split(/\s+/);

    if (words.length >= 2) {
        return (
            words[0][0] + words[1][0]
        ).toUpperCase();
    }

    return cleanName.slice(0, 2).toUpperCase();
}

function updateAuthUI() {
    const loggedIn = Boolean(currentUser);

    if (sidebarAuthButton) {
        if (loggedIn) {
            const fullName =
                currentUser.name ||
                currentUser.username ||
                "Hariharan";

            const initials = getUserInitials(fullName);

            sidebarAuthButton.innerHTML = `
                <span class="profile-avatar">
                    ${initials}
                </span>

                <span class="profile-name"></span>

                <span class="logout-label">
                    Logout
                </span>
            `;

            sidebarAuthButton.querySelector(
                ".profile-name"
            ).textContent = fullName;

            sidebarAuthButton.title =
                "Logout from FlowMind AI";

        } else {
            sidebarAuthButton.innerHTML = `
                <span class="profile-avatar">?</span>

                <span class="profile-name">
                    Login / Sign up
                </span>
            `;

            sidebarAuthButton.title =
                "Login or create an account";
        }
    }

    if (topLoginButton) {
        topLoginButton.textContent =
            loggedIn ? "Logout" : "Login";
    }
}


/* ==========================================================
   19. AUTH BUTTON
========================================================== */

function handleAuthButton() {
    if (currentUser) {
        logoutUser();
    } else {
        openAuth();
    }
}


/* ==========================================================
   20. LOGOUT
========================================================== */

async function logoutUser() {
    try {
        await requestJSON("/api/logout", {
            method: "POST",
            body: JSON.stringify({})
        });

        currentUser = null;

        updateAuthUI();

        if (documentList) {
            documentList.innerHTML = `
                <div class="empty-state">
                    Login to view documents.
                </div>
            `;
        }

        if (uploadStatus) {
            uploadStatus.textContent = "";
        }

        closeAuth();

        // Keep local chat history on this browser.
        // The server session is logged out.

    } catch (error) {
        console.error("Logout error:", error);
        alert("Unable to logout. Please try again.");
    }
}


/* ==========================================================
   21. REQUIRE LOGIN
========================================================== */

function requireLogin(callback) {
    if (!currentUser) {
        openAuth();
        return;
    }

    if (typeof callback === "function") {
        callback();
    }
}


/* ==========================================================
   22. PDF UPLOAD
========================================================== */

async function uploadDocument(file) {
    if (!file) return;

    if (!currentUser) {
        openAuth();
        return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        if (uploadStatus) {
            uploadStatus.textContent =
                "Please select a PDF file.";
        }
        return;
    }

    const formData = new FormData();
    formData.append("file", file);

    if (uploadStatus) {
        uploadStatus.textContent =
            "Uploading " + file.name + "...";
    }

    try {
        const response = await fetch("/api/upload", {
            method: "POST",
            credentials: "same-origin",
            body: formData
        });

        let data = {};

        try {
            data = await response.json();
        } catch {
            data = {};
        }

        if (!response.ok) {
            throw new Error(
                data.error ||
                data.message ||
                "Document upload failed."
            );
        }

        if (uploadStatus) {
            uploadStatus.textContent =
                data.message || "Document uploaded successfully.";
        }

        await loadDocuments();

    } catch (error) {
        console.error("Upload error:", error);

        if (uploadStatus) {
            uploadStatus.textContent = error.message;
        }

    } finally {
        fileInput.value = "";
    }
}


/* ==========================================================
   23. LOAD DOCUMENTS
========================================================== */

async function loadDocuments() {
    if (!documentList) return;

    if (!currentUser) {
        documentList.innerHTML = `
            <div class="empty-state">
                Login to view documents.
            </div>
        `;
        return;
    }

    try {
        const data = await requestJSON("/api/documents");

        const documents = Array.isArray(data.documents)
            ? data.documents
            : [];

        documentList.innerHTML = "";

        if (documents.length === 0) {
            documentList.innerHTML = `
                <div class="empty-state">
                    No documents uploaded yet.
                </div>
            `;
            return;
        }

        documents.forEach(filename => {
            const item = document.createElement("div");

            item.className = "document-item";

            item.innerHTML = `
                <svg viewBox="0 0 24 24"
                     fill="none"
                     xmlns="http://www.w3.org/2000/svg">

                    <path d="M6 2.75H14L19 7.75V20
                             C19 20.69 18.44 21.25 17.75 21.25H6
                             C5.31 21.25 4.75 20.69 4.75 20V4
                             C4.75 3.31 5.31 2.75 6 2.75Z"
                          stroke="#9B5CFF"
                          stroke-width="1.6"
                          stroke-linejoin="round"/>

                    <path d="M14 2.75V8H19"
                          stroke="#38BDF8"
                          stroke-width="1.6"
                          stroke-linejoin="round"/>

                    <path d="M8 13H16M8 16H14"
                          stroke="#94A3B8"
                          stroke-width="1.5"
                          stroke-linecap="round"/>
                </svg>

                <span class="document-name"></span>
            `;

            item.querySelector(
                ".document-name"
            ).textContent = filename;

            documentList.appendChild(item);
        });

    } catch (error) {
        console.error("Document loading error:", error);

        documentList.innerHTML = `
            <div class="empty-state">
                Unable to load documents.
            </div>
        `;
    }
}


/* ==========================================================
   24. CHECK CURRENT USER
========================================================== */

async function checkUser() {
    try {
        const data = await requestJSON("/api/me");

        if (data.user) {
            currentUser = data.user;
        } else if (data.logged_in && data.name) {
            currentUser = data;
        } else {
            currentUser = null;
        }

    } catch (error) {
        currentUser = null;
        console.log("No active login session.");
    }

    updateAuthUI();

    if (currentUser) {
        await loadDocuments();
    } else {
        documentList.innerHTML = `
            <div class="empty-state">
                Login to view documents.
            </div>
        `;
    }
}


/* ==========================================================
   25. EVENT LISTENERS
========================================================== */

if (sendButton) {
    sendButton.addEventListener("click", sendMessage);
}

if (userInput) {
    userInput.addEventListener("keydown", event => {
        if (
            event.key === "Enter" &&
            !event.shiftKey
        ) {
            event.preventDefault();
            sendMessage();
        }
    });
}

if (historySearch) {
    historySearch.addEventListener("input", renderHistory);
}

if (fileInput) {
    fileInput.addEventListener("change", event => {
        const file = event.target.files[0];

        if (file) {
            uploadDocument(file);
        }
    });
}

if (authModal) {
    authModal.addEventListener("click", event => {
        if (event.target === authModal) {
            closeAuth();
        }
    });
}


/* ==========================================================
   26. INITIALIZE APPLICATION
========================================================== */

async function initializeFlowMind() {
    loadSavedChats();

    currentChatId = null;

    renderHistory();
    renderMessages();
    updateAuthUI();

    await checkUser();
}

document.addEventListener(
    "DOMContentLoaded",
    initializeFlowMind
);
