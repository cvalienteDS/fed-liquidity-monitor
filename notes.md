Para evitar el web scraping de la página oficial de la Fed, utilizaremos la API de FRED (Federal Reserve Bank of St. Louis), que es gratuita y actualiza los datos en formato JSON/XML de manera estable.

El informe se publica todos los jueves a las 16:30 (Hora de Nueva York / EST). El script debería programarse (Cron job) para ejecutarse poco después de esa hora (p. ej., jueves a las 17:00 EST).

IDs de las Series Requeridas en la API de FRED:
Reservas Bancarias (Reservas): WRESBAL (Reserve Balances with Federal Reserve Banks)

Cuenta del Tesoro (TGA): WTGABC (U.S. Treasury, General Account)

Repo Inverso (RRP): RRPONTSYD (Reverse Repurchase Agreements)

3. Lógica del Negocio (Contexto Macroeconómico)
El balance de la Fed funciona como un sistema de vasos comunicantes. El dinero que está en la cuenta del gobierno (TGA) o aparcado por los fondos en el repo inverso (RRP) está "congelado" (no circula). Cuando esos saldos bajan, el dinero fluye hacia las cuentas de los bancos comerciales (Reservas), lo que genera un aumento de la liquidez real en los mercados.