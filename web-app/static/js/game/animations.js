const MONKEY_ANIMATIONS = [
    { name: "idle", folder: "Idle", frames: 3, rate: 4, repeat: -1 },
    { name: "run", folder: "Run", frames: 7, rate: 12, repeat: -1 },
    { name: "jump", folder: "Jump", frames: 7, rate: 10, repeat: 0 }
];

function preloadMonkeyAnimations(scene) {
    MONKEY_ANIMATIONS.forEach(animation => {
        for (let i = 1; i <= animation.frames; i++) {
            scene.load.image(
                `monkey-${animation.name}-${i}`,
                `assets/characters/${animation.folder}/${animation.folder}${i}.png`
            );
        }
    });
}

function createMonkeyAnimations(scene) {
    MONKEY_ANIMATIONS.forEach(animation => {
        if (scene.anims.exists("monkey-"+ animation.name)){
            return;
        }

        const frames = [];

        for (let i = 1; i <= animation.frames; i++) {
            frames.push({
                key: `monkey-${animation.name}-${i}`
            });
        }

        scene.anims.create({
            key: `monkey-${animation.name}`,
            frames: frames,
            frameRate: animation.rate,
            repeat: animation.repeat
        });
    });

    scene.monkeySprite = scene.add.sprite(
        scene.player.x,
        scene.player.y,
        "monkey-idle-1"
    );

    scene.monkeySprite.setScale(0.28);
    scene.monkeySprite.setDepth(10);
    scene.player.setAlpha(0);
    scene.monkeySprite.play("monkey-idle");
}

function updateMonkeyAnimation(scene) {
    const body = scene.player.body;
    const sprite = scene.monkeySprite;

    sprite.setPosition(
        scene.player.x,
        scene.player.y + 3
    );

    let state = "idle";

    if (!body.blocked.down) {
        state = "jump";
    } else if (Math.abs(body.velocity.x) > 0) {
        state = "run";
    }

    const animationKey = `monkey-${state}`;

    if (sprite.anims.currentAnim?.key !== animationKey) {
        sprite.play(animationKey);
    }
}
