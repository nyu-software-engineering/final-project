const config = {
    type: Phaser.AUTO,
    width: 800,
    height: 360,
    parent: "game-container",
    backgroundColor: "#b9dfed",
    physics: {
        default: "arcade",
        arcade: {
            gravity: { y: 800 }
        }
    },
    scene: {
        preload: preload,
        create: create,
        update: update
    }
};

function createPlatform(scene, x, y, width) {
    const collisionWidth = width*0.94 - 32;

    const platform = scene.add.rectangle(
        x, y, collisionWidth, 60, 0x567d46
    );

    scene.physics.add.existing(platform, true);
    decoratePlatform(scene, platform, x, y, width);
    scene.physics.add.collider(scene.player, platform);
}

function preload() {
    preloadMonkeyAnimations(this);
    preloadEnvironment(this);
    preloadCollectibles(this);
}

function create(data = {}) {
    createEnvironment(this);

    this.physics.world.setBounds(
        0, 0, 2600, 540, true, true, true, false
    );

    this.player = this.add.rectangle(100, 456, 32, 48, 0x8b5a2b);
    this.physics.add.existing(this.player);
    this.player.body.setSize(38, 48, false);
    this.player.body.setCollideWorldBounds(true);

    createMonkeyAnimations(this);

    createPlatform(this, 240, 510, 480);
    createPlatform(this, 760, 510, 380);
    createPlatform(this, 1235, 490, 390);
    createPlatform(this, 1730, 510, 420);
    createPlatform(this, 2315, 480, 570);

    createCollectibles(this);
    createObstacles(this);

    this.cameras.main.setBounds(0, 0, 2600, 540);
    this.cameras.main.startFollow(this.player);

    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasLoud = false;

    setupLifecycle(this, data.autoStart);
}

function update() {
    if (this.gameEnded || this.gamePaused) {
        return;
    }

    const body = this.player.body;
    const voiceState = getVoiceState();

    const loud = voiceState === "jump";

    const walk = this.cursors.right.isDown ||
        voiceState === "walk" || loud;

    const jump = Phaser.Input.Keyboard.JustDown(
        this.cursors.space
    ) || (loud && !this.wasLoud);

    if (body.blocked.down) {
        body.setVelocityX(walk ? 150 : 0);

        if (jump) {
            body.setVelocityX(150);
            body.setVelocityY(-400);
        }
    }

    if (this.player.y > 580) {
        endGame(this, "You fell into a gap!");
        return;
    }

    if (this.player.x >= 2530 && body.blocked.down) {
        endGame(this, "You reached the end of the jungle!", true);
        return;
    }

    this.wasLoud = loud;

    updateMonkeyAnimation(this);
    updateEnvironment(this);
}

const game = new Phaser.Game(config);