// Automatically scroll to the bottom of the forum chat so users see the latest responses first
document.addEventListener("DOMContentLoaded", function() {
    const forumContainer = document.getElementById("forumContainer");
    if (forumContainer) {
        forumContainer.scrollTop = forumContainer.scrollHeight;
    }
});