function preloadCollectibles(scene) {
    scene.load.image(
        "banana",
        "assets/collectibles/Banana.png"
    );
}

function createCollectibles(scene) {
    scene.score = 0;
    scene.bananasCollected = 0;

    scene.scoreText = scene.add.text(20, 20, "Score: 0", {
        fontSize: "24px",
        color: "#ffffff",
        backgroundColor: "#333333",
        padding: { x: 10, y: 5 }
    });

    scene.scoreText.setScrollFactor(0);
    scene.scoreText.setDepth(20);

    scene.bananas = scene.physics.add.staticGroup();

    const positions = [
        [250, 456],
        [400, 456],
        [680, 456],
        [880, 456],
        [1150, 436],
        [1350, 436],
        [1650, 456],
        [1850, 456],
        [2150, 426],
        [2450, 426]
    ];

    for (const [x, y] of positions) {
        const banana = scene.bananas.create(x, y, "banana");

        banana.setDisplaySize(28, 28);
        banana.refreshBody();
    }

    scene.physics.add.overlap(
        scene.player,
        scene.bananas,
        collectBanana,
        null,
        scene
    );
}

function collectBanana(player, banana) {
    if (!banana.active) {
        return;
    }

    banana.disableBody(true, true);

    this.bananasCollected += 1;
    this.score += 10;

    this.scoreText.setText("Score: " + this.score);
}