# Sprites settings

## CAPITANO
walk.speed:5
run.speed:10
width:100
height:100
crouch_height:45

## UFO
speed:2
vertical_speed:3
view_radius:500
score:100
shoot.interval:2.0
bullet.speed: 5
width:96
height:96

## BULLET_PLASMA
speed:20
width:40
height:20

## BULLET_ENERGY
width:40
height:40

## GAME
show_legend: true
lives: 3

## SERGENTE
width:100
height:100
speed:2
patrol_range:300
shoot_interval:1.5
bullet_speed:7
view_range_x:600
view_range_y:80
view_angle:40
shoot_height:65
crouch_shoot_height:30
score:150

## CARROARMATO
width:160
height:120
speed:1.5
patrol_range:300
shoot_interval:2.5
bullet_speed:9
view_range_x:800
view_range_y:100
view_angle:40
shoot_height:78
score:300

## SNIPER
width:125
height:100
speed:1.5
patrol_range:300
shoot_interval:2.5
bullet_speed:12
view_range_x:1350
view_range_y:780
view_angle:60
shoot_height:52
crouch_shoot_height:34
score:250

## MARESCIALLO
width:170
height:110
speed:2
patrol_range:300
shoot_interval:1.2
bullet_speed:8
view_range_x:600
view_range_y:90
view_angle:40
shoot_height:69
score:400

## METEORITE
width:60
height:60
speed:6
interval:3
score:50

## ANELLO
width:50
height:50
score:25

## TRAPFIRE
width:100
height:100
cycles:3
fps:15

## GRANATA
speed:9
lift:9
radius:120
interval:1.0
# Levels settings

## level
id=1
lenght: 4000
height: 1080
backgroundtype: texture
backgroundtexture: texture/OIP (1).jpg

SPRITE name:CAPITANO, x:100.0, y:50.0
SPRITE name:PORTAL, x:3280.0, y:120.0, goto:2
SPRITE name:CARROARMATO, x:3550.0, y:760.0
SPRITE name:SNIPER, x:2310, y:500.0
SPRITE name:SERGENTE, x:3450.0, y:550.0
SPRITE name:MARESCIALLO, x:3760.0, y:330.0
SPRITE name:UFO, x:1800.0, y:790.0
SPRITE name:CARROARMATO, x:1120.0, y:50.0, behavior:guard
SPRITE name:METEORITE, x:2050.0, y:1040.0
SPRITE name:METEORITE, x:2810.0, y:470.0
SPRITE name:METEORITE, x:3480.0, y:250.0
SPRITE name:TRAPFIRE, x:1540.0, y:50.0
SPRITE name:TRAPFIRE, x:1940.0, y:500.0
SPRITE name:TRAPFIRE, x:1010.0, y:270.0
SPRITE name:TRAPFIRE, x:2370.0, y:50.0
SPRITE name:SNIPER, x:1130.0, y:270.0, flipx:true, behavior:guard

PIATTAFORMA x:2000.0, y:50.0, width:4000.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
ASCENSORE x:1290.0, y:270.0, endx:1500.0, endy:500.0, speed:2.0, width:200.0, height:30.0, color:GRAY, texture:texture/brick1.jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:480.0, y:190.0, width:380.0, height:30.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:1000.0, y:270.0, width:380.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:1790.0, y:500.0, width:380.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:2300.0, y:500.0, width:380.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:2720.0, y:1080.0, width:60.0, height:880.0, color:WHITE, texture:texture/brick2.jpg, texturewidth:100.0, textureheight:100.0
ASCENSORE x:2590.0, y:500.0, endx:2590.0, endy:80.0, speed:2.0, width:200.0, height:30.0, color:GRAY, texture:texture/brick1.jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:2135.0, y:450.0, width:50.0, height:400.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
ASCENSORE x:3080.0, y:80.0, endx:3080.0, endy:760.0, speed:2.0, width:200.0, height:30.0, color:GRAY, texture:texture/brick1.jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:3525.0, y:760.0, width:690.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:3690.0, y:550.0, width:620.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:3205.0, y:710.0, width:50.0, height:660.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:3540.0, y:330.0, width:620.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:2370.0, y:270.0, width:240.0, height:50.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0
PIATTAFORMA x:2465.0, y:450.0, width:50.0, height:180.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:60.0, textureheight:60.0

## level
id=2
lenght: 4000
height: 1080
backgroundtype: parallax
parallaximage 1: images\city_1.png
parallaximage 2: images\city_2.png
parallaximage 3: images\city_3.png
parallaximage 4: images\city_4.png
parallaximage 5: images\city_5.png
parallaximage 6: images\city_6.png
parallaximage 7: images\city_7.png
parallaximage 8: images\city_8.png

SPRITE name:CAPITANO, x:170.0, y:200.0
SPRITE name:UFO, x:1080.0, y:560.0
SPRITE name:PORTAL, x:3950.0, y:230.0, goto:3
SPRITE name:PORTAL, x:45.0, y:252.0, goto:1
SPRITE name:SERGENTE, x:3460.0, y:170.0
SPRITE name:MARESCIALLO, x:3020.0, y:170.0
SPRITE name:CARROARMATO, x:2420.0, y:170.0
SPRITE name:CARROARMATO, x:2050.0, y:170.0
SPRITE name:SNIPER, x:3300.0, y:500.0
SPRITE name:ANELLO, x:3900.0, y:960.0

PIATTAFORMA x:2000.0, y:170.0, width:4000.0, height:170.0, color:WHITE, texture:texture/OIP (3).jpg, texturewidth:200.0, textureheight:200.0
PIATTAFORMA x:3290.0, y:500.0, width:180.0, height:60.0, color:RED, texture:texture/brick1.png
ASCENSORE x:3720.0, y:190.0, endx:3720.0, endy:920.0, speed:2.0, width:200.0, height:20.0, color:GRAY
PIATTAFORMA x:3910.0, y:920.0, width:180.0, height:40.0, color:RED, texture:texture/brick1.png
ASCENSORE x:670.0, y:200.0, endx:1140.0, endy:800.0, speed:2.0, width:200.0, height:20.0, color:GRAY

## level
id=3
lenght: 1920
height: 1080
backgroundtype: parallax
parallaximage 1: images\mountains_1.png
parallaximage 2: images\mountains_2.png
parallaximage 3: images\mountains_3.png
parallaximage 4: images\mountains_4.png
parallaximage 5: images\mountains_5.png

SPRITE name:CAPITANO, x:50.0, y:170.0
SPRITE name:UFO, x:2000.0, y:880.0
SPRITE name:PORTAL, x:1860.0, y:250.0, goto:4

PIATTAFORMA x:960.0, y:170.0, width:1920.0, height:50.0, color:TRANSPARENT

## level
id=4
lenght: 4000
height: 1080
backgroundtype: parallax
parallaximage 1: images\parallax_forest_1.png
parallaximage 2: images\parallax_forest_2.png
parallaximage 3: images\parallax_forest_3.png
parallaximage 4: images\parallax_forest_4.png
parallaximage 5: images\parallax_forest_5.png
parallaximage 6: images\parallax_forest_6.png
parallaximage 7: images\parallax_forest_7.png

SPRITE name:CAPITANO, x:80.0, y:290.0

PIATTAFORMA x:2000.0, y:280.0, width:4000.0, height:280.0, color:TRANSPARENT
