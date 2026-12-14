function preloadEnvironment(scene) {
    scene.load.image(
        "jungle",
        "assets/backgrounds/JungleBackground.png"
    );

    scene.load.image(
        "clouds",
        "assets/backgrounds/Clouds.png"
    );

    scene.load.image(
        "island",
        "assets/platforms/BigIsland.png"
    );
}

function createEnvironment(scene) {
    scene.jungle = scene.add.tileSprite(
        0, 0, 960, 540, "jungle"
    );

    scene.jungle.setOrigin(0);
    scene.jungle.setScrollFactor(0);
    scene.jungle.setTileScale(0.35);
    scene.jungle.setDepth(-20);
    scene.jungle.setAlpha(0.55);

    scene.clouds = scene.add.tileSprite(
        0, 0, 960, 220, "clouds"
    );

    scene.clouds.setOrigin(0);
    scene.clouds.setScrollFactor(0);
    scene.clouds.setTileScale(0.5);
    scene.clouds.setDepth(-10);
    scene.clouds.setAlpha(0.20);
}

function updateEnvironment(scene) {
    const scroll = scene.cameras.main.scrollX;

    scene.jungle.tilePositionX = scroll * 0.35;
    scene.clouds.tilePositionX = scroll * 0.15;
}

function decoratePlatform(scene, platform, x, y, width) {
    scene.add.image(x, y - 38, "island")
        .setOrigin(0.5, 0)
        .setDisplaySize(width, 100)
        .setDepth(0);

    platform.setAlpha(0);
}
