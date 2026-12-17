// backend endpoint where questions are sent
const API_URL = "http://localhost:8002/query";

// grab the HTML elements need to read or update
const form = document.getElementById("query-form");
const input = document.getElementById("question-input");
const submitBtn = document.getElementById("submit-btn");
const statusBox = document.getElementById("status");

// runs when user submits form
form.addEventListener("submit", async (event) => {
  // stops page from refreshing
  event.preventDefault();
  statusBox.classList.remove("hidden");
  // cannot double click
  submitBtn.disabled = true;
  statusBox.textContent = "Checking inventory, please wait...";
  
  try {
    // send the user's question to the backend as JSON
    const reply = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: input.value.trim() }),
    });

    if (reply.ok) {
      // request success
      const { answer } = await reply.json();
      statusBox.textContent = answer;
    } else {
      // backend responded with an error status
      statusBox.textContent = "Something went wrong. Please try again.";
    }
  } catch {
    // network error or backend is offline
    statusBox.textContent = "AI Query Service unavailable. Make sure the backend is running and try again.";
  } finally {
    // unlock the submit button when finished
    submitBtn.disabled = false;
  }
});