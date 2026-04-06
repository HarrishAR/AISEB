// selecting all required elements
const start_btn = document.querySelector(".start_btn button");
const info_box = document.querySelector(".info_box");
const exit_btn = info_box.querySelector(".buttons .quit");
const continue_btn = info_box.querySelector(".buttons .restart");
const quiz_box = document.querySelector(".quiz_box");
const result_box = document.querySelector(".result_box");
const option_list = document.querySelector(".option_list");
const time_line = document.querySelector("header .time_line");
const timeText = document.querySelector(".timer .time_left_txt");
const timeCount = document.querySelector(".timer .timer_sec");
const waitTxt = document.querySelector(".result_box .wait_text");
const camOpen = document.querySelector(".camera");

// --- PROCTORING UI ELEMENTS ---
let lastWarningCount = 0;
const warningModal = document.getElementById("warningModal");
const warningTitle = document.getElementById("warningTitle");
const warningMessage = document.getElementById("warningMessage");
const warningCountBox = document.getElementById("warningCountBox");
const acknowledgeBtn = document.getElementById("acknowledgeBtn");
const cameraBox = document.querySelector(".camera");

// --- TIMER TRACKING VARIABLES FOR PAUSING ---
let counter;
let counterLine;
let current_time_left = 15;
let current_width_value = 0;
let is_paused = false;

// --- 1. TAB SWITCHING SECURITY ---
document.addEventListener("visibilitychange", () => {
    // If the student switches tabs while the quiz is active
    if (document.visibilityState === "hidden" && quiz_box.classList.contains("activeQuiz")) {
        fetch('/tab_switch', { method: 'POST' })
            .catch(err => console.error("Tab switch logging failed", err));
    }
});

// --- 2. MODAL ACKNOWLEDGE (RESUME TIMER) ---
if (acknowledgeBtn) {
    acknowledgeBtn.onclick = () => {
        warningModal.classList.remove("show");
        is_paused = false; // Unpause the system
        
        // Resume timers exactly from where they left off
        startTimer(current_time_left);
        startTimerLine(current_width_value);
    };
}

// if startQuiz button clicked
start_btn.onclick = () => {
    info_box.classList.add("activeInfo"); // show info box
    camOpen;
};

// if exit quiz button clicked
exit_btn.onclick = () => {
    location.replace("./quiz.html");
};

// if continue quiz button clicked
continue_btn.onclick = () => {
    info_box.classList.remove("activeInfo"); // hide info box
    quiz_box.classList.add("activeQuiz"); // show quiz
    showQuetions(0);
    queCounter(1);
    
    // Set base timers
    current_time_left = 15;
    current_width_value = 0;
    startTimer(current_time_left);
    startTimerLine(current_width_value);

    // Polls the server every 1 second to check for cheating
    setInterval(checkMalpractice, 1000); 
};

/**
 * Enhanced Malware Monitoring Logic (Strict but Fair)
 */
function checkMalpractice() {
    fetch('/get_status')
        .then(response => response.json())
        .then(data => {
            if (data.count > 0) {
                cameraBox.classList.add("warning-active");
                
                // Show Modal Popup ONLY if it's a NEW strike
                if (data.count > lastWarningCount) {
                    lastWarningCount = data.count; // Update memory
                    
                    // Format message (removes the "WARNING X/5:" part from the AI string)
                    let cleanMessage = data.status.split(": ")[1] || data.status;
                    warningMessage.innerText = cleanMessage;
                    warningCountBox.innerText = `Warning ${data.count}/5`;
                    
                    // --- 3. PAUSE THE TIMER ---
                    is_paused = true;
                    clearInterval(counter);
                    clearInterval(counterLine);
                    
                    warningModal.classList.add("show"); // Trigger blur & popup
                    
                    // If limit reached, lock the screen forever and submit
                    if (data.terminate) {
                        warningTitle.innerText = "EXAM TERMINATED";
                        warningMessage.innerText = "You have exceeded the maximum number of malpractice warnings.";
                        warningCountBox.style.display = "none";
                        acknowledgeBtn.style.display = "none"; // Hide button so they can't close it
                        
                        // Wait 3 seconds for them to read it, then submit
                        setTimeout(() => {
                            showResult();
                        }, 3000);
                    }
                }
            } else {
                cameraBox.classList.remove("warning-active");
            }
        })
        .catch(error => console.log('Waiting for AI stream...'));
}

function showQuetions(index){
    const que_text = document.querySelector(".que_text");

    let que_tag = 
        "<span>" +
        questions[index].numb + ". " + 
        questions[index].question +
        "</span>";

    let option_tag = 
        '<div class="option"><span>' +
        questions[index].options[0] + 
        "</span></div>" +
        '<div class="option"><span>' +
        questions[index].options[1] + 
        "</span></div>" +
        '<div class="option"><span>' +
        questions[index].options[2] + 
        "</span></div>" +
        '<div class="option"><span>' +
        questions[index].options[3] + 
        "</span></div>" ;

    que_text.innerHTML = que_tag; 
    option_list.innerHTML = option_tag; 

    const option = option_list.querySelectorAll(".option");

    for (let i=0; i<option.length; i++){
        option[i].setAttribute("onclick", "optionSelected(this)");
    }
}

let que_count = 0;
let que_numb = 1;
let userScore = 0;

let tickIconTag = '<div class="icon tick"><i class="fas fa-check"></i></div>';
let crossIconTag = '<div class="icon cross"><i class="fas fa-times"></i></div>';

function optionSelected(answer){
    clearInterval(counter); 
    clearInterval(counterLine); 
    let userAns = answer.textContent; 
    let correcAns = questions[que_count].answer; 
    const allOptions = option_list.children.length; 

    if (userAns == correcAns){
        userScore += 1; 
        answer.classList.add("correct"); 
        answer.insertAdjacentHTML("beforeend", tickIconTag); 
        console.log("Correct Answer");
    }
    else{
        answer.classList.add("incorrect"); 
        answer.insertAdjacentHTML("beforeend", crossIconTag); 
        console.log("Wrong Answer");

        for (let i=0; i<allOptions; i++){
            if(option_list.children[i].textContent == correcAns){
                option_list.children[i].setAttribute("class", "option correct"); 
                option_list.children[i].insertAdjacentHTML("beforeend", tickIconTag); 
            }
        }
    }
    for(let i=0; i<allOptions; i++){
        option_list.children[i].classList.add("disabled"); 
    }
    next_btn.classList.add("show"); 
}

const next_btn = document.querySelector("footer .next_btn");
const bottom_ques_counter = document.querySelector("footer .total_que");

next_btn.onclick = () => {
    if(que_count < questions.length-1){
        que_count++;
        que_numb++;
        showQuetions(que_count);
        queCounter(que_numb);
        clearInterval(counter);
        clearInterval(counterLine);
        
        // Reset base values for next question
        current_time_left = 15;
        current_width_value = 0;
        
        startTimer(current_time_left);
        startTimerLine(current_width_value);
        timeText.textContent = 'Time Left';
        next_btn.classList.remove("show");
    }
    else{
        clearInterval(counter);
        clearInterval(counterLine);
        showResult();
    }
};

function queCounter(index){
    let totalQueCounTag = 
        "<span><p>"+
        index +
        "</p> of <p>"+
        questions.length +
        "</p> Questions</span>"
    bottom_ques_counter.innerHTML = totalQueCounTag;
}

// --- UPDATED TIMERS FOR PAUSING ---
function startTimer(time){
    current_time_left = time;
    counter = setInterval(timer, 1000);
    function timer() {
        if (!is_paused) {
            timeCount.textContent = current_time_left; 
            current_time_left--; 

            if(current_time_left < 9){
                let addZero = timeCount.textContent;
                timeCount.textContent = "0" + addZero; 
            }

            if (current_time_left < 0){
                clearInterval(counter);
                timeText.textContent = "Time Off"; 
                const allOptions = option_list.children.length;
                let correcAns = questions[que_count].answer;
                for (let i=0; i<allOptions; i++){
                    if(option_list.children[i].textContent == correcAns){
                        option_list.children[i].setAttribute("class", "option correct");
                        option_list.children[i].insertAdjacentHTML("beforeend", tickIconTag);
                    }
                }
                for(let i=0; i<allOptions; i++){
                    option_list.children[i].classList.add("disabled");
                }
                next_btn.classList.add("show");
            }
        }
    }
}

function startTimerLine(time){
    current_width_value = time;
    counterLine = setInterval(timer, 29);
    function timer(){
        if (!is_paused) {
            current_width_value += 1;
            time_line.style.width = current_width_value + "px";
            if(current_width_value > 549){
                clearInterval(counterLine);
            }
        }
    }
}

function showResult(){
    info_box.classList.remove("activeInfo"); 
    quiz_box.classList.remove("activeQuiz"); 
    result_box.classList.add("activeResult"); 
    const scoreText = result_box.querySelector(".score_text");

    if (userScore > 3){
        let scoreTag =  
            "<span>Congrats! You got <p>" + userScore +
            "</p> out of <p>"+ questions.length +
            "</p></span>";
        scoreText.innerHTML = scoreTag;
    }
    else{
        let scoreTag = 
            "<span>Nice, You got <p>"+ userScore+
            "</p> out of <p>"+
            questions.length +
            "</p></span>";
        scoreText.innerHTML = scoreTag;
    }
    
    // Automatically redirect back to the login/home screen after 10 seconds
    setTimeout(function() {
        window.location.href = 'http://127.0.0.1:5000';
    }, 10000);
}

// Disable screenshot logic
window.addEventListener('screenshotTaken', function(e) {
    e.preventDefault();
});

// Disable screen recording logic
window.addEventListener('beforeunload', function(e) {
    if (typeof MediaRecorder !== 'undefined' && typeof stream !== 'undefined') {
        var mediaRecorder = new MediaRecorder(stream);
        mediaRecorder.ondataavailable = function(e) {};
        mediaRecorder.onstop = function() {};
        mediaRecorder.stop();
    }
});