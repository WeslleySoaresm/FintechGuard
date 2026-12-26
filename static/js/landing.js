"use strict";

document.addEventListener("DOMContentLoaded", () => {
    initializeYear();
    initializeNavigation();
    initializeReveal();
    initializeBalance();
    initializeDashboard();
    initializeCardBuilder();
    initializeFaq();
    initializeLaunchForm();
});

function initializeYear() {
    const year = document.getElementById("current-year");
    if (year) year.textContent = new Date().getFullYear();
}

function initializeNavigation() {
    const toggle = document.querySelector(".menu-toggle");
    const links = document.querySelector(".nav-links");
    const actions = document.querySelector(".nav-actions");
    if (!toggle || !links || !actions) return;

    function closeMenu() {
        links.classList.remove("open");
        actions.classList.remove("open");
        document.body.classList.remove("menu-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.setAttribute("aria-label", "Abrir menu");
    }

    toggle.addEventListener("click", () => {
        const isOpen = !links.classList.contains("open");
        links.classList.toggle("open", isOpen);
        actions.classList.toggle("open", isOpen);
        document.body.classList.toggle("menu-open", isOpen);
        toggle.setAttribute("aria-expanded", String(isOpen));
        toggle.setAttribute("aria-label", isOpen ? "Fechar menu" : "Abrir menu");
    });

    document.querySelectorAll(".nav-links a, .nav-actions a").forEach((link) => {
        link.addEventListener("click", closeMenu);
    });
}

function initializeReveal() {
    const elements = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window)) {
        elements.forEach((element) => element.classList.add("visible"));
        return;
    }

    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add("visible");
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.12 });

    elements.forEach((element) => observer.observe(element));
}

function initializeBalance() {
    const button = document.querySelector(".balance-toggle");
    const balance = document.querySelector("[data-balance]");
    if (!button || !balance) return;
    let visible = true;

    button.addEventListener("click", () => {
        visible = !visible;
        balance.textContent = visible ? "R$ 24.780,50" : "R$ ••••••";
        button.textContent = visible ? "◉" : "○";
        button.setAttribute("aria-label", visible ? "Ocultar saldo" : "Mostrar saldo");
    });
}

function initializeDashboard() {
    const states = {
        overview: {
            title: "Visão geral",
            balance: "R$ 24.780,50"
        },
        cards: {
            title: "Meus cartões",
            balance: "2 cartões ativos"
        },
        activity: {
            title: "Minhas atividades",
            balance: "18 movimentações"
        },
        assistant: {
            title: "Assistente inteligente",
            balance: "Proteção em dia"
        }
    };
    const buttons = document.querySelectorAll(".side-item");
    const title = document.querySelector("[data-dashboard-title]");
    const balance = document.querySelector("[data-dashboard-balance]");
    const chart = document.querySelector(".summary-chart");

    buttons.forEach((button) => {
        button.addEventListener("click", () => {
            const state = states[button.dataset.tab];
            if (!state || !title || !balance) return;
            buttons.forEach((item) => item.classList.toggle("active", item === button));
            title.textContent = state.title;
            balance.textContent = state.balance;
            if (chart) {
                chart.className = `summary-chart chart-${button.dataset.tab}`;
            }
        });
    });
}

function initializeCardBuilder() {
    const input = document.getElementById("card-name-input");
    const name = document.querySelector("[data-card-name]");
    const card = document.querySelector("[data-card-preview]");
    const swatches = document.querySelectorAll(".color-swatch");
    if (!input || !name || !card) return;

    input.addEventListener("input", () => {
        const value = input.value.trim().toUpperCase();
        name.textContent = value || "SEU NOME";
    });

    swatches.forEach((swatch) => {
        swatch.addEventListener("click", () => {
            swatches.forEach((item) => item.classList.toggle("active", item === swatch));
            const color = swatch.dataset.color;
            const themes = {
                "#39e67f": "",
                "#2d83ff": "card-blue",
                "#9b6cff": "card-purple",
                "#ffb44d": "card-orange",
                "#1a2220": "card-black"
            };
            card.classList.remove("card-blue", "card-purple", "card-orange", "card-black");
            if (themes[color]) card.classList.add(themes[color]);
        });
    });
}

function initializeFaq() {
    const items = document.querySelectorAll(".faq-list details");
    items.forEach((item) => {
        item.addEventListener("toggle", () => {
            if (!item.open) return;
            items.forEach((other) => {
                if (other !== item) other.open = false;
            });
        });
    });
}

function initializeLaunchForm() {
    const form = document.getElementById("launch-form");
    const status = document.getElementById("launch-status");
    if (!form || !status) return;

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const button = form.querySelector("button");
        const payload = Object.fromEntries(new FormData(form));
        button.disabled = true;
        button.textContent = "Enviando...";
        status.textContent = "";
        status.classList.remove("error");

        try {
            const response = await fetch("/api/public/early-access", {
                method: "POST",
                headers: { "Content-Type": "application/json", "Accept": "application/json" },
                body: JSON.stringify(payload)
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) {
                const detail = Array.isArray(data.detail) ? data.detail[0]?.msg : data.detail;
                throw new Error(detail || "Não foi possível concluir seu cadastro.");
            }
            form.reset();
            status.textContent = data.message || "Pronto! Seu acesso antecipado foi registrado.";
        } catch (error) {
            status.textContent = error.message || "Não foi possível conectar. Tente novamente.";
            status.classList.add("error");
        } finally {
            button.disabled = false;
            button.innerHTML = "Entrar na lista <span>↗</span>";
        }
    });
}
