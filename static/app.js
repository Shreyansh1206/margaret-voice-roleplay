const $ = id => document.getElementById(id);
const MAX_SECONDS = 60;

let session = "";
let recorder = null;
let player = null;
let speechId = 0;       // changes whenever speech is cut off, so late audio is dropped
let leaving = false;   // true once the student has stopped, so late replies are ignored

async function post(path, body, type) {
  const headers = { "X-Session": session };
  if (type) headers["Content-Type"] = type;
  let response;
  try {
    response = await fetch("/api/" + path, { method: "POST", headers, body });
  } catch {
    throw new Error("The app's server is not answering. Is it still running?");
  }
  if (!response.ok) throw new Error((await response.json()).error);
  return response;
}

function status(text, isError = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", isError);
}

function busy(isBusy) {
  $("talk").disabled = isBusy;
  $("finish").disabled = isBusy;
}

function show(id) {
  for (const part of ["intro", "practice", "stopped", "feedback"]) $(part).hidden = part !== id;
  $("stop").hidden = id !== "practice";
}

// textContent is used everywhere, so nothing said or generated can run as HTML.
function add(tag, className, text, parent) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.textContent = text;
  parent.append(element);
  return element;
}

function addLine(kind, name, text) {
  const line = add("div", "line " + kind, "", $("log"));
  add("b", "", name, line);
  add("span", "", text, line);
  $("log").scrollTop = $("log").scrollHeight;
}

// ---- Voice out ----

function hush() {
  speechId++;
  if (player) player.pause();
  player = null;
  if (window.speechSynthesis) speechSynthesis.cancel();
}

async function speak(text) {
  hush();
  const id = speechId;
  try {
    const audio = await (await post("speech")).blob();
    if (id !== speechId) return;
    player = new Audio(URL.createObjectURL(audio));
    await player.play();
  } catch (error) {
    // Backup: the browser's own voice, so the practice can go on without the AI voice.
    console.warn("Using the browser voice:", error.message);
    if (id !== speechId || !window.speechSynthesis) return;
    const words = new SpeechSynthesisUtterance(text);
    words.lang = "en-AU";
    words.rate = 0.9;
    speechSynthesis.speak(words);
  }
}

// ---- Voice in ----

async function startRecording() {
  hush();
  busy(true);
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    busy(false);
    return status("I can't use the microphone. Please allow it in the browser and try again.", true);
  }
  if (leaving || $("practice").hidden) {   // stopped while the browser was asking permission
    return stream.getTracks().forEach(track => track.stop());
  }
  const parts = [];
  recorder = new MediaRecorder(stream);
  const timer = setTimeout(stopRecording, MAX_SECONDS * 1000);
  recorder.ondataavailable = event => parts.push(event.data);
  recorder.onstop = () => {
    clearTimeout(timer);
    stream.getTracks().forEach(track => track.stop());
    const type = parts[0] ? parts[0].type : "";   // Firefox leaves recorder.mimeType empty
    recorder = null;
    $("talk").textContent = "Speak";
    $("talk").classList.remove("recording");
    if (!leaving) sendTurn(new Blob(parts, { type }));
  };
  recorder.start();
  $("talk").textContent = "Done, send it";
  $("talk").classList.add("recording");
  $("talk").disabled = false;
  status("Listening. Press the button again when you've finished speaking.");
}

function stopRecording() {
  if (recorder && recorder.state === "recording") recorder.stop();
}

async function sendTurn(blob) {
  busy(true);
  status("Margaret is thinking…");
  try {
    const result = await (await post("turn", blob, blob.type)).json();
    if (leaving) return;
    status("");
    if (result.type === "unclear") {
      status("I didn't catch that. Please try again.");
    } else if (result.type === "stopped") {
      return showStopped(result.text);
    } else if (result.type === "check_in") {
      addLine("app", "Training app", result.text);
      $("controls").hidden = true;
      $("checkin").hidden = false;
      speak(result.text);
    } else {
      addLine("you", "You", result.student);
      const sign = result.change > 0 ? "+" : "";
      add("p", "note", `Noticed: ${result.noticed.join(", ") || "nothing particular"}. ` +
        `Trust ${result.trust}/10 (${sign}${result.change}), ${result.mood}.`, $("log"));
      addLine("margaret", "Margaret", result.text);
      speak(result.text);
    }
  } catch (error) {
    status(error.message, true);
  }
  busy(false);
}

// ---- Buttons ----

function showStopped(text) {
  leaving = false;
  $("stopText").textContent = text;
  show("stopped");
  speak(text);
}

// The words are in the page already, so stopping works even if the connection does not.
async function stopNow() {
  leaving = true;
  stopRecording();
  hush();
  let text = "The role-play is over, and you haven't done anything wrong. Please take a moment, then talk to your trainer.";
  $("stopText").textContent = text;
  show("stopped");
  try {
    text = (await (await post("stop")).json()).text;
    showStopped(text);
  } catch { /* the message above is already showing */ }
}

$("start").onclick = async () => {
  $("start").disabled = true;
  try {
    const result = await (await post("start")).json();
    session = result.session;
    show("practice");
    addLine("margaret", "Margaret", result.text);
    status("Press Speak when you're ready to answer her.");
    speak(result.text);
  } catch (error) {
    alertIntro(error.message);
  }
  $("start").disabled = false;
};

function alertIntro(text) {
  document.querySelectorAll("#intro .problem").forEach(p => p.remove());
  add("p", "problem", text, $("intro"));
}

$("talk").onclick = () => recorder ? stopRecording() : startRecording();
$("stop").onclick = stopNow;
$("stop2").onclick = stopNow;
$("showNotes").onchange = event => $("log").classList.toggle("notes", event.target.checked);
$("again").onclick = () => location.reload();

$("resume").onclick = async () => {
  hush();
  try {
    await post("resume");
    $("checkin").hidden = true;
    $("controls").hidden = false;
    status("Press Speak when you're ready.");
  } catch (error) {
    addLine("app", "Training app", error.message);
  }
};

$("finish").onclick = async () => {
  hush();
  busy(true);
  status("Writing your feedback…");
  try {
    const result = await (await post("feedback")).json();
    if (leaving) return;
    $("summary").textContent = result.summary;
    for (const area of ["communication", "consent", "dignity"]) {
      const card = add("div", "", "", $("areas"));
      add("h3", "", area[0].toUpperCase() + area.slice(1), card);
      if (result[area].quote) add("p", "quote", `You said: “${result[area].quote}”`, card);
      add("p", "", "Went well: " + result[area].went_well, card);
      add("p", "", "Try next time: " + result[area].try_next, card);
    }
    show("feedback");
  } catch (error) {
    status(error.message, true);
  }
  busy(false);
};
