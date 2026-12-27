# graimito-ab-m1

Experimento A/B en GitHub Actions (runner macOS Apple Silicon) de un parche
sobre [GraimitoPDF](https://github.com/frank-graimito/GraimitoPDF) v0.1.3,
el lector que lidera [PDF Arena](https://pdf-arena.com/).

El workflow genera el monstruo «abismo» de la arena con la semilla pública,
compila GraimitoPDF con y sin `graimito-mejora-interactividad.patch`,
comprueba que ambos dibujan el mismo PPM bit a bit y mide 15 parejas
alternando el orden, con 3 hilos y con 1 hilo.

El parche reduce trabajo repetido por rótulo en el análisis de contenido
(vía rápida que no puede acertar con operandos nombre/cadena, caché de
glifos medidos por lote y códigos usados recogidos en la misma pasada).
En una máquina x86 la mejora no quedó demostrada; esto lo comprueba en M1.
