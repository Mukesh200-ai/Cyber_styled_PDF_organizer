// General Cyberpunk PDF system script
document.addEventListener("DOMContentLoaded", () => {
    console.log("[CYBER_PDF_SHELL] System connection secure. All modules online.");
    
    // Simulate terminal CRT flickering randomly
    const body = document.querySelector('body');
    setInterval(() => {
        if (Math.random() > 0.995) {
            body.style.opacity = '0.96';
            setTimeout(() => {
                body.style.opacity = '1.0';
            }, 50);
        }
    }, 100);
});
