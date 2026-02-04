document.addEventListener('DOMContentLoaded', function () {
  const toggleButton = document.querySelector('.chatbot-toggle');
  const closeButton = document.querySelector('.chatbot-close');
  const chatWindow = document.querySelector('.chatbot-window');
  const sendButton = document.querySelector('.chatbot-send');
  const inputField = document.querySelector('.chatbot-input input');
  const messagesContainer = document.querySelector('.chatbot-messages');

  if (!toggleButton || !closeButton || !chatWindow || !sendButton || !inputField || !messagesContainer) {
    console.error('One or more chatbot elements not found in the DOM.');
    return;
  }

  let isToggling = false;
  toggleButton.addEventListener('click', function () {
    if (isToggling) return;
    isToggling = true;
    const isActive = chatWindow.classList.toggle('active');
    toggleButton.setAttribute('aria-expanded', isActive);
    if (isActive) {
      setTimeout(() => inputField.focus(), 300);
    }
    setTimeout(() => (isToggling = false), 300);
  });

  closeButton.addEventListener('click', function () {
    chatWindow.classList.remove('active');
    toggleButton.setAttribute('aria-expanded', 'false');
  });

  function addMessage(text, isUser) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('chatbot-message', isUser ? 'user-message' : 'bot-message');
    messageDiv.textContent = text;
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
  }

  function sendMessage() {
    const message = inputField.value.trim();
    if (!message) return;

    addMessage(message, true);
    inputField.value = '';

    const typingIndicator = document.createElement('div');
    typingIndicator.classList.add('chatbot-message', 'bot-message');
    typingIndicator.textContent = 'Typing...';
    typingIndicator.id = 'typing-indicator';
    messagesContainer.appendChild(typingIndicator);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: message }),
      signal: AbortSignal.timeout(10000)
    })
      .then(response => {
        if (!response.ok) throw new Error('Network response was not ok');
        return response.json();
      })
      .then(data => {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) indicator.remove();
        if (data.response) {
          addMessage(data.response, false);
        } else {
          addMessage('Sorry, I encountered an error processing your request.', false);
        }
      })
      .catch(error => {
        console.error('Error:', error);
        const indicator = document.getElementById('typing-indicator');
        if (indicator) indicator.remove();
        addMessage('Sorry, I\'m having trouble connecting right now. Please try again later.', false);
      });
  }

  sendButton.addEventListener('click', sendMessage);
  inputField.addEventListener('keypress', function (e) {
    if (e.key === 'Enter') sendMessage();
  });
});