function createObstacles(scene) {
    scene.obstacles = scene.physics.add.staticGroup();

    const positions = [
        [330, 465],
        [780, 465],
        [1270, 445],
        [1770, 465],
        [2320, 435]
    ];

    for (const [x, y] of positions) {
        const obstacle = scene.add.rectangle(
            x, y, 28, 30, 0x654321
        );

        obstacle.setStrokeStyle(2, 0x352415);
        obstacle.setDepth(2);

        scene.physics.add.existing(obstacle, true);
        scene.obstacles.add(obstacle);
    }

    scene.physics.add.overlap(
        scene.player,
        scene.obstacles,
        hitObstacle,
        null,
        scene
    );
}

function hitObstacle(player, obstacle) {
    endGame(this, "You hit an obstacle!");
}