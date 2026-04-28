const video = document.getElementById("video");

// 🎥 START CAMERA
navigator.mediaDevices.getUserMedia({ video: true })
.then(stream => {
    video.srcObject = stream;
})
.catch(err => console.error("Camera error:", err));


// 📸 CAPTURE IMAGE
function captureImage() {
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0);

    return canvas.toDataURL("image/jpeg");
}


// 🟢 REGISTER FACE
async function register() {
    const name = document.getElementById("nameInput").value;

    if (!name) {
        alert("Enter name");
        return;
    }

    const image = captureImage();

    const res = await fetch("http://127.0.0.1:5000/register", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            name: name,
            image: image
        })
    });

    const data = await res.json();
    console.log("REGISTER:", data);
    alert(data.msg || "Registered");
}


// 🔵 RECOGNIZE FACE + AUTO ATTENDANCE
async function recognize() {
    const image = captureImage();

    const res = await fetch("http://127.0.0.1:5000/recognize", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            image: image
        })
    });

    const data = await res.json();
    console.log("RECOGNIZE:", data);

    if (data.status === "success") {
        document.getElementById("result").innerText = data.name;
        loadAttendance();
    } else {
        document.getElementById("result").innerText = "Unknown";
    }
}


// 📊 LOAD ATTENDANCE
async function loadAttendance() {
    const res = await fetch("http://127.0.0.1:5000/attendance/today");
    const data = await res.json();

    const table = document.getElementById("table");

    table.innerHTML = data.map(row => `
        <tr>
            <td>${row.name}</td>
            <td>${row.timestamp}</td>
            <td>${row.status}</td>
        </tr>
    `).join("");
}


// 🔁 AUTO LOAD ON PAGE START
loadAttendance();