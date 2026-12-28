# Actualización monetaria del euro (base 2008)

**Memoria metodológica y diccionario de datos** · Versión 1.0 · 28 de diciembre de 2026

## 1. Objetivo y alcance

El programa estima, por anualidades, qué importe nominal sería equivalente a 1.000 EUR de 2008 según diferentes conceptos de valor del dinero. Su ámbito monetario es la zona del euro (no toda la Unión Europea) porque España comparte la moneda y su política monetaria. El ámbito de consumo principal de contraste es España.

La magnitud principal elegida para este proyecto es un índice alternativo de expansión monetaria por unidad de producción real. El programa calcula, además, el equivalente según la inflación de consumo observada y los deflactores de las cuentas nacionales. El usuario puede elegir cualquiera de los modelos mediante `--modelo`. No existe una única «inflación real» válida para todos los usos: poder adquisitivo de una cesta, valor externo de la moneda, coste de financiación y capacidad de adquisición de patrimonio son conceptos distintos.

**Distinción esencial:** el modelo M3/PIB real no mide el precio observado de una cesta española. Es una estimación monetaria condicionada a la hipótesis de velocidad constante. Puede ser mayor o menor que el IPC/IPCA. No se afirma que la divergencia entre ambos pruebe que la inflación oficial sea incorrecta ni que las series oficiales sean infalibles. Todos los insumos automatizados proceden de fuentes institucionales; el cálculo alternativo es independiente de la fórmula de actualización por IPC, no de las instituciones estadísticas. El PIB real también se construye con información de precios y volúmenes.

### Interpretación según el propósito

- **Actualización por poder adquisitivo observado:** IPCA español o deflactor de consumo español. Si se busca conservar una cesta concreta, se recomienda medir esa cesta con precios comparables, no sustituirlos por una medida de oferta monetaria.
- **Depreciación monetaria teórica:** M3/PIB real de la eurozona. Es el resultado por defecto por el interés expreso del proyecto en la expansión monetaria.
- **Contrastes:** IPCA de la eurozona, deflactor del PIB de la eurozona y M3 bruto. Sirven para detectar diferencias de alcance y sensibilidad; no representan límites estadísticos ni se suman entre sí.

## 2. Modelo monetario principal y fundamentos

Partimos de la identidad cuantitativa del dinero: `M × V = P × Q`. M es la cantidad de dinero; V, la velocidad de circulación respecto al agregado de actividad; P, el nivel de precios del agregado; Q, la cantidad producida en términos reales. La identidad permite escribir `P = (M × V) / Q`.

En el escenario monetario del programa se fija `V_t / V_2008 = 1`, es decir, no se introduce una variación de velocidad en el factor estimado. No se presupone que esto describa todos los años. La literatura reconoce que los movimientos de velocidad y la demanda de dinero pueden romper la relación contemporánea entre crecimiento monetario e inflación; la evidencia es más sólida a horizontes largos. [1, 2]

### Fórmulas (generalizables a cualquier importe y año base)

- `M_t` = media aritmética de los 12 índices mensuales ajustados de M3 del año t.
- `Y_t` = índice anual del PIB real (volumen encadenado) de la eurozona.
- `b` = año base, por defecto 2008; `A_b` = importe base, por defecto 1.000 EUR.
- `F_t = (M_t / M_b) / (Y_t / Y_b)`.
- `I_t = 100 × F_t` (índice monetario normalizado a 100 en el año base).
- `A_t = A_b × F_t` (importe nominal equivalente estimado en el año t).
- `Δ anual_t = 100 × (A_t / A_(t-1) - 1)` (variación del importe exigido, no el inverso de este).
- `Δ acumulada_t = 100 × (F_t - 1)` (aumento del importe necesario respecto a la base).
- `D_t = 100 × (1 - 1 / F_t)` (pérdida de valor estimada, positiva si el dinero se deprecia y negativa si se aprecia).

El importe base conserva su valor nominal en su propio año, y su diferencia interanual no se calcula. La diferencia acumulada es cero en la base. No se suman tasas anuales y no se redondean los factores intermedios. El cálculo admite disminuciones monetarias y aprecia el dinero si el factor cae por debajo de uno.

### Por qué no se añade automáticamente la velocidad observada

Si se define `V = PIB nominal / M3`, el dinero se cancela al sustituir V en la identidad monetaria, y la solución `P = PIB nominal / PIB real` es el deflactor del PIB (cuando se usan agregados de composición y unidades coherentes). No se obtiene una nueva estimación independiente de precios. En el programa se exponen la velocidad aproximada a partir del saldo M3 y el factor de velocidad implícita como diagnósticos; su peso en el modelo monetario es cero. El supuesto de velocidad constante es explícito, no una afirmación empírica.

## 3. Ponderaciones exactas: no son porcentajes arbitrarios

La fórmula se expresa como producto de índices normalizados elevados a exponentes (elasticidades). En logaritmos, el exponente es la contribución relativa del crecimiento de la variable. Un exponente +1 significa que el factor varía proporcionalmente a la variable; -1 significa variación inversa. Cero significa que ese índice no entra directamente en esa fórmula. No son pesos de una cesta de compra, no deben sumar 100 % ni pueden interpretarse como porcentajes de gasto.

| Índice fuente | Exponente monetario | Razón del exponente |
|---|---:|---|
| `m3_indice` (M3 ajustado EA) | +1 | Numerador de la oferta monetaria relativa. |
| `pib_real_ea` | -1 | Corrige por el crecimiento de producción real. |
| `m3_saldo` (saldo M3 EA) | 0 | Diagnóstico de velocidad, no vuelve a contar M3. |
| `pib_nominal_ea` | 0 | Diagnóstico y deflactor PIB; no sustituye al PIB real. |
| `ipca_es` | 0 | Contraste de consumo español. |
| `ipca_ea` | 0 | Contraste del área monetaria. |
| `consumo_nominal_es` | 0 | Numerador del deflactor de consumo en otro modelo. |
| `consumo_real_es` | 0 | Denominador del deflactor de consumo en otro modelo. |

No se calcula un promedio ponderado de IPCA y M3/PIB. El dinero en circulación y los precios pueden reflejar parte de los mismos procesos: sumarlos, o fijar pesos 50/50 sin calibración, crearía una cifra de difícil interpretación. Si se quisiera un único índice de precios alternativo basado en una cesta, los pesos deberían surgir de cantidades o participaciones de gasto de esa cesta, no de la elección arbitraria de porcentajes entre variables macroeconómicas.

### Ponderaciones por modelo seleccionable

| Modelo CLI | Índices con exponente distinto de cero | Interpretación |
|---|---|---|
| `monetario` (predeterminado) | M3 ajustado +1; PIB real EA -1 | Escenario a velocidad constante. |
| `ipca-es` | IPCA ES +1 | Precios de consumo en España. |
| `ipca-ea` | IPCA EA +1 | Precios en la eurozona. |
| `deflactor-consumo` | Consumo nominal ES +1; consumo real ES -1 | Precio implícito del consumo privado. |
| `deflactor-pib-ea` | PIB nominal EA +1; PIB real EA -1 | Precio implícito de producción final. |
| `m3-bruto` | M3 ajustado +1 | Dilución relativa por cantidad monetaria, sin corregir producción. |

Todos los factores se normalizan en el año base antes de aplicar los exponentes. El modelo elegido alimenta las columnas generales; todos los contrastes disponibles aparecen en columnas separadas. La tabla de metadatos registra los exponentes para cada modelo.

## 4. Fichas detalladas de los índices descargados

### 4.1 M3 ajustado - índice de saldos teóricos, BCE

**Nombre en programa:** `m3_indice`. Fuente: Banco Central Europeo, conjunto de datos BSI (estadísticas de balances de instituciones financieras monetarias). Serie `BSI.M.U2.Y.V.M30.X.I.U2.2300.Z01.E` [3, 4]. Frecuencia mensual; eurozona de composición variable, ajustada estacionalmente y por días laborables según la clave Y. Es un índice, no millones de euros.

M3 es un agregado monetario amplio: M1 (efectivo y depósitos a la vista), otros depósitos líquidos incluidos en M2 y ciertos instrumentos monetarios negociables de corto plazo. No equivale al balance del BCE ni a toda la riqueza financiera. Los bancos comerciales crean y destruyen depósitos al conceder y amortizar crédito, entre otros mecanismos; por ello M3 es conceptualmente más amplio que la base monetaria. [3]

**Razón de elección:** aproxima la cantidad de medios líquidos disponible en la economía del euro, en vez de contar solo dinero físico. Se utiliza el índice de saldos teóricos ajustados, no la variación bruta del saldo: el BCE calcula variaciones de transacciones eliminando cambios de clasificación, revaloraciones y otros ajustes no transaccionales. Esto reduce saltos artificiales de una serie histórica. [4, 5]

**Ponderación:** +1 en el modelo monetario y en el modelo M3 bruto; 0 en los demás. **Limitaciones:** no todo ese dinero se gasta, ni se distribuye igual, y su crecimiento puede reflejar preferencias de liquidez. No es una medida de inflación anual por sí sola. Se exige un año con doce observaciones; se usa su media simple, no diciembre contra diciembre. El BCE utiliza medias de sus índices ajustados con convenciones propias (incluyendo extremos semiponderados en algunos cálculos). Nuestra media simple es una decisión replicable del proyecto, no una reproducción exacta de todas sus tasas publicadas.

### 4.2 PIB real de la eurozona - Eurostat

**Nombre:** `pib_real_ea`. Fuente: Eurostat, `nama_10_gdp`, filtros `freq=A`, `unit=CLV_I20`, `na_item=B1GQ`, `geo=EA`. PIB a precios de mercado en volumen encadenado, índice 2020=100. Anual. [6, 7]

**Razón:** si la producción real aumenta, un crecimiento de la oferta monetaria de igual proporción no implicaría necesariamente la misma presión sobre los precios que si la producción no cambiase. Al dividir por un índice de volumen, no descontamos de forma incorrecta el crecimiento nominal que incluye aumentos de precios.

**Ponderación:** -1 en el monetario y en el deflactor del PIB de EA. 0 en los demás. **Limitaciones:** el PIB no mide riqueza acumulada ni toda transacción de activos; se revisa. Sus volúmenes dependen de métodos de deflactación. Se selecciona `EA` (composición variable) para acompañar M3 `U2`. La composición de la unión monetaria cambia en el periodo; aun siendo series oficiales encadenadas, pueden quedar efectos de cobertura o rupturas. Se preservan las marcas de observación; no se mezcla silenciosamente con EA20, EA21 ni UE27.

### 4.3 Saldo M3 de la eurozona - BCE

**Nombre:** `m3_saldo`. Serie `BSI.M.U2.Y.V.M30.X.1.U2.2300.Z01.E`: importe pendiente a fin de mes en millones de euros. [3, 4] Se calcula su media para los años de doce meses. Diferente del índice ajustado de la ficha 4.1.

**Razón:** permite calcular una velocidad de rotación aproximada `PIB nominal anual / saldo M3 medio`. Es una relación flujo anual/saldo medio, no frecuencia observada de todas las transacciones. Sirve para detectar que la hipótesis de velocidad constante es discutible.

**Ponderación:** 0 en todos los modelos. **Limitaciones:** el saldo bruto puede tener saltos por ampliaciones del área, cambios de valoración o clasificación. No se emplea como sustituto silencioso del índice ajustado. El cociente se conserva como diagnóstico, no como una tasa de depreciación adicional.

### 4.4 PIB nominal de la eurozona - Eurostat

**Nombre:** `pib_nominal_ea`. Fuente: `nama_10_gdp`, filtros `freq=A`, `unit=CP_MEUR`, `na_item=B1GQ`, `geo=EA`; millones de euros corrientes. [6, 7]

**Razón:** permite derivar el deflactor implícito del PIB mediante el cociente entre las variaciones del PIB nominal y real. También es el numerador de la velocidad M3 aproximada. El deflactor del PIB cubre precios de la producción final nacional, no exclusivamente bienes de consumo adquiridos por los hogares.

**Ponderación:** 0 en monetario; +1 en `deflactor-pib-ea`. **Limitaciones:** no es una cesta fija de consumo; su composición cambia y los datos pueden revisarse. Si se usa la velocidad implícita basada en el índice M3 ajustado, su producto con M3/PIB real reproduce el deflactor del PIB por construcción.

### 4.5 IPCA general de España - Eurostat

**Nombre:** `ipca_es`. Fuente: `prc_hicp_ainr`, filtros `freq=A`, `unit=INX_A_AVG`, `coicop18=TOTAL`, `geo=ES`. Media anual, referencia 2025=100. [8, 9]

**Razón:** representa la evolución de precios del consumo con una metodología armonizada entre países; es un contraste directo de lo que mide un índice de precios de consumo frente a la expansión monetaria. Se elige IPCA, no IPC nacional, para aplicar exactamente la misma familia de datos en España y la eurozona. La cuantía no es automáticamente intercambiable con el IPC general nacional del INE.

**Ponderación:** 0 en monetario; +1 en `ipca-es`. **Limitaciones:** no es una medición de coste de vida personal ni sigue la capacidad de compra de activos, por ejemplo vivienda en propiedad. Las ponderaciones cambian y se ajustan características de calidad. No se le atribuye la capacidad de medir todo el bienestar económico ni se presupone sesgo direccional. [9, 10]

### 4.6 IPCA general de la eurozona - Eurostat

**Nombre:** `ipca_ea`. Fuente: `prc_hicp_ainr`, mismos filtros que España, excepto `geo=EA`. [8, 9]

**Razón:** permite comprobar cómo evolucionan los precios en la zona que comparte la moneda; sirve para contextualizar divergencias de inflación entre España y eurozona. No se sustituye el índice español por el europeo ni se suman ambos.

**Ponderación:** 0 en monetario; +1 en `ipca-ea`. **Limitaciones:** es un agregado del área monetaria y no refleja las ponderaciones de consumo de una familia española particular. Los cambios de composición deben considerarse en análisis de largo plazo.

### 4.7 Consumo final nominal de hogares e ISFLSH, España - Eurostat

**Nombre:** `consumo_nominal_es`. Fuente: `nama_10_gdp`; filtros `freq=A`, `unit=CP_MEUR`, `na_item=P31_S14_S15`, `geo=ES`. Millones de euros corrientes de gasto de consumo final de hogares e instituciones sin fines de lucro al servicio de los hogares (ISFLSH). [6, 11]

**Razón:** ofrece una vía alternativa para aproximar precios implícitos del consumo privado desde cuentas nacionales en vez de actualizar únicamente mediante el IPCA. Incluye la cobertura definida por la contabilidad nacional, no solo el gasto monetario de una cesta de IPC.

**Ponderación:** 0 en monetario; +1 en `deflactor-consumo`. **Limitaciones:** pasar de gasto total nominal a inflación exige corregir por volumen; el incremento nominal por sí solo refleja más compras, cambios de composición, población y precios. No representa una cesta de cantidades de 2008 fija para cada año.

### 4.8 Consumo final real de hogares e ISFLSH, España - Eurostat

**Nombre:** `consumo_real_es`. Misma operación y geografía que ficha 4.7, pero con `unit=CLV_I20` (volumen encadenado, índice 2020=100). [6, 11]

**Razón:** permite descontar las variaciones de cantidad del gasto nominal para construir un índice de precios implícito del consumo privado, mediante `(consumo nominal_t / consumo nominal_b) / (consumo real_t / consumo real_b)`.

**Ponderación:** 0 en monetario; -1 en `deflactor-consumo`. **Limitaciones:** parte de la construcción de volúmenes se apoya en información de índices de precios. Por tanto, este contraste no es completamente independiente de las estadísticas de precios oficiales. Puede revisarse y no representa exclusivamente el consumo monetario de un hogar individual.

## 5. Variables deliberadamente excluidas del cálculo principal

- **M1, M2 y base monetaria:** no deben sumarse a M3 puesto que hay solapamiento entre agregados. Se podrían analizar modelos alternativos con un solo agregado monetario, no usar varios juntos. M3 permite una definición amplia de liquidez.
- **Tipos oficiales del BCE y Euríbor:** miden condiciones de financiación y remuneración; no depreciación directa de un billete. Los tipos reales se obtienen ajustando el tipo nominal por la inflación del periodo. No se añade el interés a una actualización del dinero en efectivo. Fuentes: BCE, tipos oficiales [12]; EMMI para Euríbor.
- **Tipo de cambio efectivo nominal y real del euro:** refleja valor externo y competitividad relativa frente a una cesta de monedas y precios de socios comerciales. Importa si la cantidad se quiere destinar a consumo extranjero. Los bienes importados ya pueden pasar a precios españoles. No se añade un cambio de divisa a toda la cesta española. Fuente: BCE [13].
- **Vivienda, oro o índices bursátiles:** son precios de activos, no medidas universales de consumo. Pueden originar índices separados de capacidad de adquisición de patrimonio, cada uno con sus propias cantidades y fuentes. La compra de vivienda y el alquiler no deben contabilizarse a la vez como si representaran el mismo gasto. Los índices de oferta de portales inmobiliarios tampoco equivalen a precios de transacción.
- **M3 mundial:** suma agregados con monedas, definiciones y coberturas diferentes. No representa directamente la cantidad de euros utilizada en España.
- **Precios sectoriales privados:** una cesta independiente puede usar estudios de supermercados de OCU, series de alquiler de portales (ofertas, no transacciones), facturas de suministros y precios comerciales históricos. El paquete no inventa series anuales ni encadena estudios incompatibles. [14, 15]

### Cómo incorporar una cesta de precios no institucional en una futura versión

Para aproximar un coste de vida alternativo con precios de mercado, hay que definir cantidades comparables `q_i,b` en 2008 y precios observados `p_i,t` en cada año. El índice de cesta fija sería `C_t = 100 × suma(q_i,b × p_i,t) / suma(q_i,b × p_i,b)` y el importe equivalente `A_b × C_t / 100`. El peso de cada artículo es `q_i,b × p_i,b / coste_cesta_b`; los pesos suman 100 %, son transparentes y dependen del gasto base. Los cambios de formato, calidad y cobertura deben documentarse. Se podrían obtener cantidades/pesos de presupuestos reales o una encuesta histórica, y confrontar fuentes privadas e institucionales. [14, 15, 16]

Esa operación exige recopilar precios comparables para todo el periodo, no hay una serie universal privada que este proyecto haya verificado de 2008 a 2026. Si se obtiene una cesta válida, se debe publicar su resultado como modelo de precios y comparar contra el monetario; no mezclar ambos con porcentajes arbitrarios.

## 6. Descarga, normalización, cobertura y tratamiento de errores

**BCE**: API REST SDMX, base `https://data-api.ecb.europa.eu/service/data/BSI/`; se añade la clave sin prefijo `BSI.`, `startPeriod=AAAA-01`, `endPeriod=AAAA-12` y `format=csvdata`. Se leen `TIME_PERIOD`, `OBS_VALUE`, `KEY` y `OBS_STATUS` cuando están presentes. Formato esperado: `AAAA-MM`. Se rechazan duplicados, claves distintas y valores no positivos. [4, 5, 17]

**Eurostat**: API Statistics 1.0 JSON-stat 2.0, base `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/`; se añade el conjunto y los filtros de cada ficha más `sinceTimePeriod=AAAA`, `untilTimePeriod=AAAA`, `lang=EN`. Se leen los índices por su posición temporal, preservando los huecos y las marcas de observación (`status`). Se verifica que se devuelve una sola serie anual. [7, 8, 18]

Cada serie tiene su base de referencia original. Antes de calcular factores se divide por el valor de esa misma serie en el año base; no es necesario que BCE y Eurostat publiquen índices bajo una misma base de referencia. Los saldos nominales se expresan en las unidades de origen; las razones respecto a la base son adimensionales.

La salida incluye todos los años solicitados. No rellena huecos con cero, no extrapola desde el último dato ni calcula variaciones interanuales saltando un año ausente. Si no existen 12 meses M3, se deja el año monetario pendiente. Si falta un dato indispensable en el año base, el programa falla; si falta en un año posterior, deja pendiente el resultado de ese modelo. `--estricto` falla también con años históricos incompletos del modelo seleccionado o fuentes de contraste que no se descarguen.

Para 2026, a fecha 28/12/2026, no debe presuponerse que estén disponibles todas las series anuales. Cuando falten, el resultado queda pendiente y el número de meses observados se informa. Incluso si una anualidad aparece publicada, puede estar revisada, estimada o provisional. Se conserva la marca de fuente y se evita etiquetar como definitivo lo que no se ha verificado. El programa no genera proyecciones para años futuros.

**Caché y trazabilidad:** cada respuesta válida se guarda con URL exacta, fecha UTC de consulta y huella SHA-256. En una ejecución nueva se vuelve a consultar; `--offline` reutiliza exclusivamente archivos de caché del mismo intervalo y comprueba su integridad. No recurre silenciosamente a datos obsoletos si una descarga falla. El archivo `*.metadata.json` registra URLs, huellas, versiones, ponderaciones y avisos. Así es posible reproducir una tabla aunque posteriormente las fuentes revisen sus cifras.

Validación en red realizada el 28/12/2026: se recuperaron correctamente las ocho series de BCE y Eurostat para 2008-2026 tras reintentar una consulta inicialmente lenta. Se obtuvieron 18 anualidades completas (2008-2025) y una fila pendiente para 2026, con 10 meses de M3 disponibles al extraer los datos. El ejemplo incluido se generó a partir de esas respuestas reales y conserva los datos originales y sus metadatos; es una estimación propia, no una publicación oficial. Además, se ejecutaron 14 pruebas unitarias e integrales con datos sintéticos, claramente separados del ejemplo real.

## 7. Diccionario de resultados

| Campo | Definición |
|---|---|
| `anio` | Ejercicio del registro. |
| `importe_equivalente_eur` | Estimación seleccionada por `--modelo`, expresada en EUR corrientes. |
| `variacion_anual_pct` | Cambio del importe con respecto al año anterior (vacío si falta cualquiera de los dos años). |
| `variacion_acumulada_pct` | Cambio del importe respecto al importe base. |
| `perdida_valor_modelo_pct` | Pérdida de valor según el inverso del factor; negativa = apreciación. |
| `indice_modelo_base100` | Factor seleccionado × 100. |
| `modelo` / `indices_utilizados` | Modelo seleccionado y sus exponentes. |
| `estado_datos` / `flags_modelo` | Disponibilidad y avisos de las observaciones fuente. |
| `m3_meses_disponibles` / `m3_saldo_meses_disponibles` | Meses con dato en cada año, de 0 a 12. |
| `m3_indice`, `pib_real_ea`, etc. | Valores fuente originales, con las unidades de sus fichas. Para M3, media anual. |
| `*_variacion_pct` / `*_flag` | Cambio de cada serie fuente respecto al año anterior y sus marcas. |
| `importe_monetario_eur` | Importe con M3 ajustado / PIB real, sea o no el modelo elegido. |
| `importe_m3_bruto_eur` | Importe corregido únicamente por crecimiento del índice M3. |
| `importe_ipca_es_eur` / `importe_ipca_ea_eur` | Importes equivalentes por IPCA de cada área. |
| `importe_deflactor_consumo_es_eur` | Importe según deflactor del consumo privado español. |
| `importe_deflactor_pib_ea_eur` | Importe según deflactor del PIB del área monetaria. |
| `*_indice_base100` | Índice normalizado de cada modelo de contraste (más sus equivalentes en EUR). |
| `diferencia_monetario_vs_ipca_pct` | Diferencia relativa entre importe monetario e importe IPCA español; no son puntos porcentuales. |
| `velocidad_m3_aprox` | PIB nominal EA / saldo M3 medio EA (veces por año; diagnóstico aproximado). |
| `velocidad_implicita_indice_base100` | 100 × factor deflactor del PIB / factor monetario. Identidad diagnóstica, no validación independiente. |
| `fuentes_con_datos` | Series que disponen de observación anual para el año. |

Los campos sin datos quedan vacíos en CSV y son `null` en JSON. En CSV se usa separador punto y coma, encabezado en español técnico y UTF-8 con BOM para compatibilidad. De forma opcional `--decimal-coma` usa coma decimal. Los cálculos se mantienen con precisión de punto flotante antes de exportar. Los avisos de fuente no se interpretan como evidencia de errores sistemáticos; deben revisarse cuando afecten comparaciones importantes.

## 8. Referencias y documentos técnicos

Todas las series están identificadas en el código por conjunto, clave y filtros. Las referencias siguientes permiten verificar definiciones y decisiones. Fecha de elaboración: 28/12/2026.

[1] BCE, *Money and inflation*, 25/09/2023. Relación de largo plazo entre dinero, producción y precios. https://www.ecb.europa.eu/press/key/date/2023/html/ecb.sp230925_1~7ad8ef22e2.en.html

[2] BCE, Working Paper 2940, *The quantity theory of money, 1870–2020*. Véase sección de la ecuación cuantitativa y cambios de velocidad. https://www.ecb.europa.eu/pub/pdf/annex/ecb.wp.2940.en.pdf

[3] BCE, agregados monetarios y definiciones de M1, M2 y M3. https://www.ecb.europa.eu/stats/money_credit_banking/monetary_aggregates/html/index.en.html

[4] BCE, Working Paper 2600, anexo, tabla B1, p. 39 impresa: claves del índice de saldos teóricos y saldo M3. https://www.econstor.eu/bitstream/10419/246177/1/ecb.wp2600.pdf#page=41

[5] BCE, *Data Portal Technical notes*, enero de 2026, pp. 3, 9–11. Composición de la zona del euro, ajustes de transacciones, tasas y medias. https://data.ecb.europa.eu/sites/default/files/2026-01/ECB%20Data%20Portal%20Technical%20notes.pdf

[6] Eurostat, cuentas nacionales anuales, `nama_10_gdp`. https://ec.europa.eu/eurostat/databrowser/view/nama_10_gdp/default/table

[7] Eurostat, guía SDMX 2.1: estructura de `NAMA_10_GDP`, códigos B1GQ, CP_MEUR y filtros. https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/data-query

[8] Eurostat, IPCA anual (clasificación ECOICOP v2), `prc_hicp_ainr`. https://ec.europa.eu/eurostat/web/products-datasets/-/prc_hicp_ainr

[9] Eurostat, IPCA general e inflación armonizada, `tec00118`. https://ec.europa.eu/eurostat/databrowser/product/view/TEC00118

[10] INE, preguntas frecuentes sobre el IPC: diferencia entre índice de precios y coste de vida y experiencia individual de precios. https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736176802&idp=1254735976607&menu=faq

[11] Eurostat, consumo final de hogares e ISFLSH, volumen (definición). https://ec.europa.eu/eurostat/databrowser/product/page/teina021

[12] BCE, histórico de tipos de interés oficiales. https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html

[13] BCE, tipos de cambio efectivos nominales y reales. https://www.ecb.europa.eu/mopo/eaec/eer/html/index.en.html

[14] OCU, estudio de supermercados publicado el 22/10/2008, metodología de cestas. https://www.ocu.org/organizacion/prensa/notas-de-prensa/2008/es-posible-ahorrar-mas-de-1-500-euros-anuales-en-la-cesta-de-la-compra406294

[15] OCU, estudio de supermercados 2025 (cesta y recogida de precios). https://www.ocu.org/organizacion/prensa/notas-de-prensa/2025/supermercados240925

[16] INE, Encuesta de Presupuestos Familiares de 2008: distribución de gastos de los hogares. https://www.ine.es/prensa/np579.pdf

[17] BCE, documentación de consulta de series por API. https://data.ecb.europa.eu/help/api/data

[18] Eurostat, documentación de API Statistics 1.0 y formato JSON-stat. https://ec.europa.eu/eurostat/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/api-statistics
