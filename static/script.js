document.addEventListener("DOMContentLoaded", () => {
    // --- 1. SES EFEKTLERİ (Web Audio API) ---
    let soundEnabled = true;
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    let audioCtx = null;

    function playSound(type) {
        if (!soundEnabled) return;
        if (!audioCtx) audioCtx = new AudioCtx();
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        const now = audioCtx.currentTime;

        if (type === "like") {
            osc.type = "sine";
            osc.frequency.setValueAtTime(520, now);
            osc.frequency.exponentialRampToValueAtTime(880, now + 0.12);
            gain.gain.setValueAtTime(0.15, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.15);
            osc.start(now); osc.stop(now + 0.15);
        } else if (type === "post") {
            osc.type = "triangle";
            osc.frequency.setValueAtTime(340, now);
            osc.frequency.exponentialRampToValueAtTime(680, now + 0.18);
            gain.gain.setValueAtTime(0.18, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.2);
            osc.start(now); osc.stop(now + 0.2);
        } else if (type === "msg") {
            osc.type = "sine";
            osc.frequency.setValueAtTime(660, now);
            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.09);
            osc.start(now); osc.stop(now + 0.09);
        } else if (type === "click") {
            osc.type = "sine";
            osc.frequency.setValueAtTime(420, now);
            gain.gain.setValueAtTime(0.07, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.05);
            osc.start(now); osc.stop(now + 0.05);
        } else if (type === "notif") {
            osc.type = "triangle";
            osc.frequency.setValueAtTime(700, now);
            osc.frequency.setValueAtTime(920, now + 0.08);
            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.01, now + 0.22);
            osc.start(now); osc.stop(now + 0.22);
        }
    }

    document.getElementById("sound-toggle").addEventListener("click", (e) => {
        soundEnabled = !soundEnabled;
        e.target.textContent = soundEnabled ? "🔊" : "🔇";
        showToast(soundEnabled ? "Ses efektleri açıldı" : "Ses efektleri kapatıldı");
    });

    function showToast(msg) {
        const container = document.getElementById("toast-container");
        const el = document.createElement("div");
        el.className = "toast";
        el.textContent = msg;
        container.appendChild(el);
        setTimeout(() => el.remove(), 3000);
    }

    // --- 2. SÜRÜKLENEBİLİR YUVARLAK HESAP BALONU ---
    const bubble = document.getElementById("floating-account");
    const accountMenu = document.getElementById("account-menu");
    let isDragging = false, moved = false, startX, startY, origX, origY;

    bubble.addEventListener("pointerdown", (e) => {
        isDragging = true;
        moved = false;
        const rect = bubble.getBoundingClientRect();
        startX = e.clientX;
        startY = e.clientY;
        origX = rect.left;
        origY = rect.top;
        bubble.setPointerCapture(e.pointerId);
    });

    bubble.addEventListener("pointermove", (e) => {
        if (!isDragging) return;
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        if (Math.abs(dx) > 4 || Math.abs(dy) > 4) moved = true;
        bubble.style.left = `${Math.max(8, Math.min(window.innerWidth - 68, origX + dx))}px`;
        bubble.style.top = `${Math.max(8, Math.min(window.innerHeight - 68, origY + dy))}px`;
        bubble.style.right = "auto";
        bubble.style.bottom = "auto";
    });

    bubble.addEventListener("pointerup", () => {
        isDragging = false;
        if (!moved) {
            playSound("click");
            accountMenu.classList.toggle("hidden");
        }
    });

    // --- 3. SEKME GEÇİŞLERİ (Ana Akış / Shorts / Gruplar) ---
    document.querySelectorAll(".nav-tab").forEach(btn => {
        btn.addEventListener("click", () => {
            playSound("click");
            document.querySelectorAll(".nav-tab").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(t => t.classList.add("hidden"));
            btn.classList.add("active");
            const target = document.getElementById(btn.dataset.tab);
            target.classList.remove("hidden");

            if (btn.dataset.tab === "feed-tab") {
                stopAutoRefresh();
                loadPosts("post");
            }
            if (btn.dataset.tab === "shorts-tab") {
                stopAutoRefresh();
                loadPosts("short");
            }
            if (btn.dataset.tab === "groups-tab") {
                loadGroups();
            }
        });
    });

    // --- 4. HESAP & OTURUM ---
    let currentUser = null;
    const authModal = document.getElementById("auth-modal");
    const loginForm = document.getElementById("login-form");
    const registerForm = document.getElementById("register-form");
    const regPassword = document.getElementById("reg-password");
    const strengthText = document.getElementById("password-strength");
    const allowWeak = document.getElementById("allow-weak-password");
    let currentStrength = "weak";

    async function checkMe() {
        const res = await fetch("/api/me");
        const data = await res.json();
        currentUser = data.username;
        const initials = document.getElementById("account-initials");
        const loggedOut = document.getElementById("logged-out-view");
        const loggedIn = document.getElementById("logged-in-view");
        if (currentUser) {
            initials.textContent = currentUser.slice(0, 2).toUpperCase();
            document.getElementById("account-username-display").textContent = `@${currentUser}`;
            loggedOut.classList.add("hidden");
            loggedIn.classList.remove("hidden");
        } else {
            initials.textContent = "?";
            loggedOut.classList.remove("hidden");
            loggedIn.classList.add("hidden");
        }
    }

    document.getElementById("open-login-btn").addEventListener("click", () => {
        accountMenu.classList.add("hidden");
        authModal.classList.remove("hidden");
        loginForm.classList.remove("hidden");
        registerForm.classList.add("hidden");
    });

    document.getElementById("open-register-btn").addEventListener("click", () => {
        accountMenu.classList.add("hidden");
        authModal.classList.remove("hidden");
        registerForm.classList.remove("hidden");
        loginForm.classList.add("hidden");
    });

    document.getElementById("close-modal").addEventListener("click", () => authModal.classList.add("hidden"));

    regPassword.addEventListener("input", () => {
        const v = regPassword.value;
        strengthText.className = "strength-text";
        if (v.length < 6) {
            strengthText.textContent = "Şifre gücü: Zayıf";
            strengthText.classList.add("strength-weak");
            currentStrength = "weak";
        } else if (/[A-Z]/.test(v) && /[0-9]/.test(v) && v.length >= 8) {
            strengthText.textContent = "Şifre gücü: Güçlü 💪";
            strengthText.classList.add("strength-strong");
            currentStrength = "strong";
        } else {
            strengthText.textContent = "Şifre gücü: Orta";
            strengthText.classList.add("strength-medium");
            currentStrength = "medium";
        }
    });

    registerForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (currentStrength === "weak" && !allowWeak.checked) {
            showToast("Güçlü şifre girin veya 'Zayıf şifreyi yine de kullan'ı işaretleyin.");
            return;
        }
        const res = await fetch("/api/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: document.getElementById("reg-username").value,
                password: regPassword.value
            })
        });
        const data = await res.json();
        if (data.success) {
            playSound("notif");
            showToast(`Hoş geldin @${data.username}!`);
            authModal.classList.add("hidden");
            registerForm.reset();
            checkMe();
        } else {
            showToast(data.message);
        }
    });

    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const res = await fetch("/api/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: document.getElementById("login-username").value,
                password: document.getElementById("login-password").value
            })
        });
        const data = await res.json();
        if (data.success) {
            playSound("post");
            showToast(`Giriş yapıldı: @${data.username}`);
            authModal.classList.add("hidden");
            loginForm.reset();
            checkMe();
        } else {
            showToast(data.message);
        }
    });

    document.getElementById("logout-btn").addEventListener("click", async () => {
        await fetch("/api/logout", { method: "POST" });
        accountMenu.classList.add("hidden");
        showToast("Çıkış yapıldı.");
        checkMe();
    });

    // --- 5. GÖNDERİLER & SHORTS ---
    document.getElementById("post-media").addEventListener("change", (e) => {
        document.getElementById("post-file-name").textContent = e.target.files[0]?.name || "";
    });
    document.getElementById("short-file").addEventListener("change", (e) => {
        document.getElementById("short-file-name").textContent = e.target.files[0]?.name || "";
    });

    async function loadPosts(type = "post") {
        const res = await fetch(`/api/posts?type=${type}`);
        const posts = await res.json();
        const list = document.getElementById(type === "post" ? "feed-list" : "shorts-list");
        list.innerHTML = "";

        if (posts.length === 0) {
            list.innerHTML = `<div class="card glass muted">Henüz ${type === "post" ? "gönderi" : "Shorts"} yok. İlkini sen paylaş!</div>`;
            return;
        }

        posts.forEach(p => {
            const card = document.createElement("article");
            card.className = type === "short" ? "card glass short-card" : "card glass";

            let mediaHtml = "";
            if (p.media_url) {
                const isVideo = /\.(mp4|webm|mov)$/i.test(p.media_url) || p.media_url.startsWith("data:video/");
                mediaHtml = isVideo
                    ? `<video src="${p.media_url}" controls class="post-media-preview"></video>`
                    : `<img src="${p.media_url}" class="post-media-preview">`;
            }

            const commentsHtml = (p.comments || []).map(c =>
                `<div class="comment-item"><strong>@${c.username}:</strong> ${c.text}</div>`
            ).join("");

            card.innerHTML = `
                <div class="post-header">
                    <div class="avatar">${p.username.slice(0, 2).toUpperCase()}</div>
                    <div>
                        <strong>@${p.username}</strong>
                        <div class="muted small">${p.created_at}</div>
                    </div>
                </div>
                <p>${p.content}</p>
                ${mediaHtml}
                <div class="post-footer">
                    <button class="action-btn" data-act="like" data-id="${p.id}">❤️ <span>${p.likes}</span></button>
                    <button class="action-btn" data-act="toggle-comment" data-id="${p.id}">💬 ${p.comments.length}</button>
                    <button class="action-btn" data-act="share" data-id="${p.id}">🔗 <span>${p.shares}</span></button>
                    <button class="action-btn" data-act="save" data-id="${p.id}">🔖 <span>${p.saves}</span></button>
                </div>
                <div class="comments-box hidden" id="comments-${p.id}">
                    <div class="comments-list">${commentsHtml}</div>
                    <div class="comment-form">
                        <input type="text" class="input-field comment-input" placeholder="Yorum yaz..." style="margin:0;">
                        <button class="btn btn-primary send-comment-btn" data-id="${p.id}">Gönder</button>
                    </div>
                </div>
            `;
            list.appendChild(card);
        });
    }

    document.getElementById("share-post-btn").addEventListener("click", async () => {
        const text = document.getElementById("post-input").value.trim();
        const file = document.getElementById("post-media").files[0];
        if (!text && !file) return showToast("Bir şeyler yaz veya dosya seç.");

        const formData = new FormData();
        formData.append("content", text);
        formData.append("post_type", "post");
        if (file) formData.append("media", file);

        await fetch("/api/posts", { method: "POST", body: formData });
        playSound("post");
        document.getElementById("post-input").value = "";
        document.getElementById("post-media").value = "";
        document.getElementById("post-file-name").textContent = "";
        showToast("Gönderi paylaşıldı!");
        loadPosts("post");
    });

    document.getElementById("upload-short-btn").addEventListener("click", async () => {
        const caption = document.getElementById("short-caption").value.trim();
        const file = document.getElementById("short-file").files[0];
        if (!file) return showToast("Lütfen bir video dosyası seç.");

        const formData = new FormData();
        formData.append("content", caption);
        formData.append("post_type", "short");
        formData.append("media", file);

        await fetch("/api/posts", { method: "POST", body: formData });
        playSound("post");
        document.getElementById("short-caption").value = "";
        document.getElementById("short-file").value = "";
        document.getElementById("short-file-name").textContent = "";
        showToast("Shorts yayınlandı! 🎬");
        loadPosts("short");
    });

    // Beğen / Yorum / Paylaş / Kaydet tıklamaları
    document.body.addEventListener("click", async (e) => {
        const btn = e.target.closest("[data-act]");
        if (btn) {
            const id = btn.dataset.id;
            const act = btn.dataset.act;
            if (act === "toggle-comment") {
                playSound("click");
                document.getElementById(`comments-${id}`).classList.toggle("hidden");
                return;
            }
            const res = await fetch(`/api/posts/${id}/action`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ action: act })
            });
            const data = await res.json();
            if (data.success) {
                playSound("like");
                const span = btn.querySelector("span");
                if (act === "like") span.textContent = data.likes;
                if (act === "save") { span.textContent = data.saves; showToast("Gönderi kaydedildi! 🔖"); }
                if (act === "share") {
                    span.textContent = data.shares;
                    navigator.clipboard?.writeText(window.location.href);
                    showToast("Paylaşım linki kopyalandı! 🔗");
                }
            }
        }

        const cBtn = e.target.closest(".send-comment-btn");
        if (cBtn) {
            const id = cBtn.dataset.id;
            const box = document.getElementById(`comments-${id}`);
            const input = box.querySelector(".comment-input");
            const text = input.value.trim();
            if (!text) return;

            const res = await fetch(`/api/posts/${id}/comments`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text })
            });
            const data = await res.json();
            if (data.success) {
                playSound("msg");
                const div = document.createElement("div");
                div.className = "comment-item";
                div.innerHTML = `<strong>@${data.username}:</strong> ${data.text}`;
                box.querySelector(".comments-list").appendChild(div);
                input.value = "";
            }
        }
    });

    // --- 6. GRUPLAR VE SOHBET (OTOMATİK CANLI YENİLEME EKLENDİ) ---
    let activeGroupId = null;
    let messageInterval = null;
    let lastMessageCount = -1;

    function startAutoRefresh(groupId) {
        stopAutoRefresh();
        lastMessageCount = -1;
        messageInterval = setInterval(() => {
            if (activeGroupId === groupId) {
                loadMessages(groupId, true);
            }
        }, 2000); // Her 2 saniyede bir yeni mesaj var mı diye kontrol eder
    }

    function stopAutoRefresh() {
        if (messageInterval) {
            clearInterval(messageInterval);
            messageInterval = null;
        }
    }

    async function loadGroups() {
        const res = await fetch("/api/groups");
        const groups = await res.json();
        const list = document.getElementById("groups-list");
        list.innerHTML = "";

        groups.forEach(g => {
            const card = document.createElement("div");
            card.className = "card glass";
            card.innerHTML = `
                <h4>${g.is_online ? "🟢" : "⚪"} ${g.name}</h4>
                <p class="muted small">Kurucu: ${g.creator} • ${g.member_count} üye</p>
                <p style="margin:8px 0;font-size:13px;">${g.description}</p>
                <button class="btn btn-primary join-group-btn" data-id="${g.id}" data-name="${g.name}" data-meta="Kurucu: ${g.creator}">
                    ${g.joined ? "Sohbeti Aç 💬" : "Katıl & Sohbet Et"}
                </button>
            `;
            list.appendChild(card);
        });

        document.querySelectorAll(".join-group-btn").forEach(btn => {
            btn.addEventListener("click", async () => {
                playSound("click");
                activeGroupId = btn.dataset.id;
                await fetch(`/api/groups/${activeGroupId}/join`, { method: "POST" });
                document.getElementById("chat-group-name").textContent = btn.dataset.name;
                document.getElementById("chat-group-meta").textContent = btn.dataset.meta;
                document.getElementById("chat-box").classList.remove("hidden");
                await loadMessages(activeGroupId, false);
                startAutoRefresh(activeGroupId);
            });
        });
    }

    document.getElementById("create-group-btn").addEventListener("click", async () => {
        const name = document.getElementById("group-name").value.trim();
        const creator = document.getElementById("group-creator").value.trim();
        const description = document.getElementById("group-desc").value.trim();

        const res = await fetch("/api/groups", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, creator, description })
        });
        const data = await res.json();
        if (data.success) {
            playSound("post");
            document.getElementById("group-name").value = "";
            document.getElementById("group-creator").value = "";
            document.getElementById("group-desc").value = "";
            showToast(`'${name}' grubu oluşturuldu!`);
            loadGroups();
        } else {
            showToast(data.message);
        }
    });

    async function loadMessages(groupId, isAuto = false) {
        const res = await fetch(`/api/groups/${groupId}/messages`);
        const msgs = await res.json();

        // Otomatik yenilemede mesaj sayısı değişmediyse ekranı boşuna sıfırlama
        if (isAuto && msgs.length === lastMessageCount) {
            return;
        }

        const hadPrevious = lastMessageCount !== -1 && msgs.length > lastMessageCount;
        lastMessageCount = msgs.length;

        const box = document.getElementById("chat-messages");
        box.innerHTML = "";
        msgs.forEach(m => {
            const div = document.createElement("div");
            div.className = "chat-msg";
            if (m.msg_type === "image" || m.msg_type === "gif") {
                div.innerHTML = `<strong>@${m.username}</strong><img src="${m.content}">`;
            } else if (m.msg_type === "video") {
                div.innerHTML = `<strong>@${m.username}</strong><video src="${m.content}" controls></video>`;
            } else {
                div.innerHTML = `<strong>@${m.username}:</strong> ${m.content}`;
            }
            box.appendChild(div);
        });
        box.scrollTop = box.scrollHeight;

        // Yeni mesaj karşı taraftan geldiyse hafif bildirim sesi çal
        if (isAuto && hadPrevious) {
            playSound("msg");
        }
    }

    document.getElementById("send-chat-btn").addEventListener("click", async () => {
        if (!activeGroupId) return;
        const input = document.getElementById("chat-text-input");
        const content = input.value.trim();
        if (!content) return;

        await fetch(`/api/groups/${activeGroupId}/messages`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ content, msg_type: "text" })
        });
        playSound("msg");
        input.value = "";
        loadMessages(activeGroupId, false);
    });

    document.getElementById("chat-file-input").addEventListener("change", async (e) => {
        if (!activeGroupId || !e.target.files[0]) return;
        const fd = new FormData();
        fd.append("file", e.target.files[0]);
        await fetch(`/api/groups/${activeGroupId}/messages`, { method: "POST", body: fd });
        playSound("msg");
        e.target.value = "";
        loadMessages(activeGroupId, false);
    });

    document.getElementById("close-chat-btn").addEventListener("click", () => {
        document.getElementById("chat-box").classList.add("hidden");
        stopAutoRefresh();
        activeGroupId = null;
    });

    // --- 7. BİLDİRİMLER ---
    document.getElementById("notif-btn").addEventListener("click", async () => {
        playSound("notif");
        const panel = document.getElementById("notif-panel");
        panel.classList.toggle("hidden");
        if (!panel.classList.contains("hidden")) {
            const res = await fetch("/api/notifications");
            const notifs = await res.json();
            const list = document.getElementById("notif-list");
            list.innerHTML = notifs.length
                ? notifs.map(n => `<div class="notif-item">${n.message}</div>`).join("")
                : `<div class="muted small">Henüz bildirim yok.</div>`;
        }
    });

    // --- Başlangıç ---
    checkMe();
    loadPosts("post");
});
