document.addEventListener("DOMContentLoaded", function () {

    const widget = document.getElementById("foodie-ai-widget");

    if (!widget) return;

    const toggle = document.getElementById("foodie-ai-toggle");
    const chat = document.getElementById("foodie-ai-chat");
    const close = document.getElementById("foodie-ai-close");

    const form = document.getElementById("foodie-ai-form");
    const input = document.getElementById("foodie-ai-input");
    const messages = document.getElementById("foodie-ai-messages");
    const sendButton = document.getElementById("foodie-ai-send");

    const endpoint = widget.dataset.endpoint;

    function addMessage(message, type) {
        const div = document.createElement("div");

        div.className = type === "user"
            ? "foodie-ai-user-message"
            : "foodie-ai-bot-message";

        div.textContent = message;

        messages.appendChild(div);
        messages.scrollTop = messages.scrollHeight;

        return div;
    }

    toggle.addEventListener("click", function () {
        chat.classList.toggle("foodie-ai-hidden");
    });

    close.addEventListener("click", function () {
        chat.classList.add("foodie-ai-hidden");
    });

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        const userMessage = input.value.trim();

        if (!userMessage) return;

        addMessage(userMessage, "user");

        input.value = "";
        sendButton.disabled = true;
        sendButton.textContent = "Wait...";

        const loadingMessage = addMessage(
            "Searching the Foodie menu...",
            "bot"
        );

        const csrfToken = form.querySelector(
            "[name=csrfmiddlewaretoken]"
        ).value;

        try {

            const response = await fetch(endpoint, {
                method: "POST",

                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrfToken
                },

                body: JSON.stringify({
                    message: userMessage
                })
            });

            const data = await response.json();

            loadingMessage.remove();

            if (!response.ok || !data.success) {
                addMessage(
                    data.message || "Sorry, something went wrong.",
                    "bot"
                );
                return;
            }

            addMessage(data.message, "bot");

            if (data.items && data.items.length > 0) {

                data.items.forEach(function (item) {

                    const card = document.createElement("div");
                    card.className = "foodie-ai-menu-card";

                    // MENU IMAGE
                        if (item.image) {
                            const image = document.createElement("img");

                            image.src = item.image;
                            image.alt = item.name;
                            image.className = "foodie-ai-menu-image";

                            image.onerror = function () {
                                image.style.display = "none";
                            };

                            card.appendChild(image);
                        }

                    // MENU NAME
                    const name = document.createElement("h4");
                    name.className = "foodie-ai-menu-name";
                    name.textContent = item.name;
                    card.appendChild(name);

                    // PRICE
                    const price = document.createElement("div");
                    price.className = "foodie-ai-menu-price";
                    price.textContent = "₹" + item.price;
                    card.appendChild(price);

                    // FOOD DETAILS
                    const details = document.createElement("div");
                    details.className = "foodie-ai-menu-details";

                    const veg = document.createElement("span");
                    veg.textContent = item.is_vegetarian
                        ? "🟢 Vegetarian"
                        : "🔴 Non-Vegetarian";

                    const popular = document.createElement("span");
                    popular.textContent = item.is_popular
                        ? "⭐ Popular"
                        : "Not Popular";

                    const availability = document.createElement("span");
                    availability.textContent = item.is_available
                        ? "✓ Available"
                        : "✕ Unavailable";

                    details.appendChild(veg);
                    details.appendChild(popular);
                    details.appendChild(availability);

                    card.appendChild(details);

                    messages.appendChild(card);
                    // SEE DETAILS BUTTON
                    const detailsButton = document.createElement("button");

                    detailsButton.className = "foodie-ai-see-details";
                    detailsButton.textContent = "See Details";

                    detailsButton.addEventListener("click", function () {
                        window.location.href = "/menu/?item=" + encodeURIComponent(item.id);
                    });

                    card.appendChild(detailsButton);

                                    });

                messages.scrollTop = messages.scrollHeight;

            }

        } catch (error) {

            loadingMessage.remove();

            addMessage(
                "Unable to connect. Please try again.",
                "bot"
            );

        } finally {

            sendButton.disabled = false;
            sendButton.textContent = "Send";
            input.focus();

        }

    });

});