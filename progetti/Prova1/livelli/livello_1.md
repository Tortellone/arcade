## level
name: Livello 1
lenght: 1920
height: 1080
backgroundtype: texture
backgroundtexture: texture/brick1.jpg
parallaximage 1: images\mountains_1.png
parallaximage 2: images\mountains_2.png
parallaximage 3: images\mountains_3.png
parallaximage 4: images\mountains_4.png
parallaximage 5: images\mountains_5.png

SPRITE name:CAPITANO, x:50.0, y:170.0
SPRITE name:UFO, x:2000.0, y:880.0
SPRITE name:OGGETTO, x:1760, y:835.0, width:95.0, height:150.0, image:sprites/sprite_porta_scifi_1x10.png, animation:event, hitcapitano:goto Livello 2

PIATTAFORMA x:960.0, y:170.0, width:1920.0, height:170.0, color:TRANSPARENT, texture:texture/OIP (3).jpg
PIATTAFORMA x:1665.0, y:760, width:510.0, height:60, color:TRANSPARENT, texture:texture/OIP (3).jpg
ASCENSORE x:1315.0, y:200, endx:1315.0, endy:760, speed:2.0, width:190.0, height:30, color:GRAY, texture:texture/brick1.png
