// static/js/tracker.js

let startTime = null;
let endTime = null;
let backspaceCount = 0;
let pauseCount = 0;
let lastKeyTime = null;

const PAUSE_THRESHOLD = 2000; 

const textArea = document.getElementById('userInput');
const submitBtn = document.getElementById('submitBtn');

textArea.addEventListener('keydown', (e) => {
    const currentTime = new Date().getTime();

    if (!startTime) {
        startTime = currentTime;
    }

    if (e.key === 'Backspace' || e.key === 'Delete') {
        backspaceCount++;
    }

    if (lastKeyTime && (currentTime - lastKeyTime > PAUSE_THRESHOLD)) {
        pauseCount++;
    }

    lastKeyTime = currentTime;
});

submitBtn.addEventListener('click', () => {
    if (!startTime) {
        alert("Please type something before submitting.");
        return;
    }
    
    endTime = new Date().getTime();
    
    const totalTimeSeconds = (endTime - startTime) / 1000;
    const textLength = textArea.value.length;
    const typingSpeed = parseFloat((textLength / totalTimeSeconds).toFixed(2)); 

    // Package the data into a neat JavaScript Object
    const typingData = {
        time_taken: totalTimeSeconds,
        backspaces: backspaceCount,
        pauses: pauseCount,
        speed: typingSpeed,
        text: textArea.value // We also send the actual text they wrote
    };

    // Send the package to our Flask backend using Fetch
    fetch('/process_typing_data', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(typingData) // Convert the JS object to a JSON string
    })
    .then(response => response.json())
    .then(data => {
        // This runs when Python successfully receives the data and replies
        console.log("Server responded:", data);
        alert("Data successfully sent to the Python server!");
        
        // Optional: Redirect the user to a "Thank You" or "Results" page
        // window.location.href = "/result"; 
    })
    .catch(error => {
        console.error("Error sending data:", error);
        alert("There was an issue connecting to the server.");
    });
});