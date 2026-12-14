function endGame(scene, reason) {
    if (scene.gameEnded) {
        return;
    }

    scene.gameEnded = true;
    scene.player.body.stop();
    scene.physics.pause();

    showGameOver(scene, reason);
}

function showGameOver(scene, reason) {
    const overlay = document.getElementById("game-over-overlay");

    document.getElementById("game-over-reason").textContent = reason;

    document.getElementById("final-score").textContent =
        "Score: " + scene.score;

    document.getElementById("final-bananas").textContent =
        "Bananas collected: " + scene.bananasCollected;

    overlay.hidden = false;

    document.getElementById("restart-button").onclick = () => {
        overlay.hidden = true;
        scene.scene.restart();
    };
}