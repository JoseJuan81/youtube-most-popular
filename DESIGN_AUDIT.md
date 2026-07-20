# Auditoría UI/UX — YouTube Trending

## Resumen
La interfaz actual expone capacidad de búsqueda, pero presenta la aplicación como un lector de tendencias. Para una herramienta de estrategia, la jerarquía debe empezar por descubrir y comparar oportunidades, dejando el listado como evidencia.

## Hallazgos

### Cabecera e información
- La cabecera mezcla navegación, título, consulta, fecha, duración, región, idioma, orden, canal, refresco y paginación contextual sin agrupación clara.
- Fecha y duración aparecen incluso cuando no afectan a `trending`; la nota “en cache local” añade ruido sin explicar utilidad.
- “Trending” permanece como título aunque cambie el modo, contradiciendo el contexto actual.
- Los controles nativos tienen tratamiento visual desigual y varios carecen de etiqueta visible.

### Affordances y filtros
- Los filtros están repartidos en hasta cuatro filas; no existe un disparador “Filtros”, recuento activo ni resumen de criterios.
- La búsqueda cambia implícitamente de `trending` a `search`, pero la navegación sólo comunica Vídeos/Canales.
- El selector de orden de canales no está conectado y aparenta funcionar.
- El ID de canal exige conocer un identificador técnico de 24 caracteres; debe permanecer como filtro avanzado, con ayuda contextual.

### Jerarquía de tarjetas
- Las tarjetas de vídeo priorizan imagen, rango y vistas; las de canal priorizan descripción y condensan métricas en una sola línea difícil de escanear.
- Faltan indicadores comparables orientados a estrategia: vistas/día, duración y eficiencia del canal.
- Canal y vídeo no comparten anatomía, estados de foco ni elevación consistente.

### Responsive
- La cabecera usa `flex-wrap` sin una arquitectura móvil: produce filas variables, controles estrechos y una zona sticky demasiado alta.
- Los objetivos táctiles de chips, pestañas y limpiar búsqueda son menores que 44 px.
- La paginación puede comprimir el texto central; debería mantener controles alcanzables y ocultar texto secundario en pantallas estrechas.
- Padding de 24 px y grids de una columna desperdician ancho útil en móviles pequeños.

### Propósito de descubrimiento de nichos
- “Trending” y “Lo más visto” colocan consumo pasivo como objetivo principal.
- No existe una acción primaria para evaluar una hipótesis de nicho ni una comparación entre oportunidades.
- El rango absoluto refuerza popularidad, no oportunidad; debe coexistir con velocidad, antigüedad, competencia y potencial.
- Refrescar caché ocupa una posición prominente pese a ser una operación de mantenimiento.

## Dirección aplicada
1. Navegación segmentada de primer nivel: **Vídeos / Canales / Nichos**, con Nichos como espacio explícito de decisión.
2. Cabecera compacta en dos niveles: contexto y búsqueda visibles; filtros secundarios dentro de un panel etiquetado, con contador activo.
3. Controles por modo: región/idioma/orden en vídeo; fecha/duración/canal sólo en búsqueda; tema/orden en canales; región/idioma en nichos.
4. Comparador de 2–3 consultas, resultados independientes y fallo por columna para preservar comparaciones parciales.
5. Tarjetas de vídeo enriquecidas con duración y vistas/día, señales más útiles que un “viral score” opaco.

## Wireframes

### Escritorio
```text
[Descubridor de oportunidades]     [Vídeos | Canales | Nichos] [Actualizar]
[Buscar vídeos/canales................................] [Filtros (2)]
[resumen de filtros activos]
---------------------------------------------------------------
[contenido / tarjetas / comparación]
```

### Comparador
```text
Nichos
Compara demanda, debilidad de oferta y monetización.
[consulta + Enter..............................] [Añadir]
[chips removibles, máximo 3]

[Consulta A]          [Consulta B]          [Consulta C]
[ 82 Explotable ]     [ 61 Prometedor ]     [error + reintentar]
[Demanda       ===]   [Demanda        ==]
[Oferta débil  ===]   [Oferta débil    =]
[Monetización  ===]   [Monetización   ==]
[medianas]             [medianas]
[top canales]          [top canales]
[explicación]          [explicación]
```

### Móvil
```text
[Descubridor]                 [Actualizar]
[Vídeos | Canales | Nichos (scroll/segmentado)]
[Buscar................................][Filtros]
------------------------------------------------
[entrada de nichos]
[chip][chip]
[columna A de ancho completo]
[columna B de ancho completo]
```

## Interacción y estados
- Navegación: `aria-current`, foco visible, objetivo mínimo 44 px.
- Filtros: panel desplegable; Escape cierra; estado abierto anunciado; criterios activos visibles en el botón.
- Entrada de nichos: Enter o “Añadir”; duplicados y cuarto elemento muestran error inline; Backspace elimina el último chip con entrada vacía.
- Columnas: skeleton y `aria-busy` independientes; error con “Reintentar”; quitar una consulta no reinicia las demás.
- Barras: incluyen etiqueta y valor textual; el color nunca es la única señal.
- Movimiento reducido: sin traslación/escalado; transiciones de opacidad instantáneas o mínimas.

## Accesibilidad
- Orden: navegación → búsqueda/entrada → filtros → paginación → resultados.
- Contraste: texto normal AA; veredictos usan texto, iconografía/etiqueta y color.
- Resultados dinámicos anunciados mediante región `aria-live="polite"`; errores con `role="alert"`.
- Miniaturas decorativas tienen `alt=""`; enlaces reciben nombre que describe destino externo.
- Dark mode mantiene tokens semánticos existentes; colores de veredicto requieren fondo suave y texto de contraste suficiente.
