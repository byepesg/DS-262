package uci.modelo;

import java.util.List;

/**
 * Rubrica academica para puntuar el indice de gravedad (0 a 100). Menor indice = mayor urgencia.
 * Cinco criterios; cada uno se califica en cinco niveles de 0 (el peor) a 20 (el mejor); el indice
 * es la suma. NO es una escala clinica real (no reemplaza SOFA, APACHE II ni el juicio medico):
 * sirve para que el proyecto asigne el indice de forma uniforme.
 */
public final class Rubrica {

    private Rubrica() { }

    /** Un nivel de un criterio: descripcion y puntos (0, 5, 10, 15 o 20). */
    public record Nivel(String descripcion, int puntos) { }

    /** Un criterio con sus cinco niveles, del peor al mejor. */
    public record Criterio(String nombre, String ayuda, List<Nivel> niveles) { }

    public static final int NIVELES = 5;
    public static final int PUNTOS_POR_NIVEL = 5;

    public static final List<Criterio> CRITERIOS = List.of(
            criterio("Respiratorio", "Oxigenación y ventilación",
                    "Falla respiratoria grave, ventilación mecánica con soporte máximo",
                    "Ventilación mecánica con soporte moderado",
                    "Oxígeno de alto flujo o dificultad respiratoria marcada",
                    "Oxígeno suplementario de bajo flujo",
                    "Respira sin ayuda y sin oxígeno"),
            criterio("Circulatorio", "Presión arterial y perfusión",
                    "Shock grave, riesgo de paro, vasopresores a dosis altas",
                    "Requiere vasopresores",
                    "Presión inestable que responde a líquidos",
                    "Presión levemente alterada y controlada",
                    "Estable"),
            criterio("Neurológico", "Nivel de conciencia",
                    "Sin respuesta (coma)",
                    "Responde solo al dolor",
                    "Somnoliento o confuso, responde a la voz",
                    "Alerta con leve desorientación",
                    "Alerta y orientado"),
            criterio("Renal y metabólico", "Función de los riñones y equilibrio del organismo",
                    "Falla renal que requiere diálisis urgente o alteración metabólica grave",
                    "Falla renal aguda importante",
                    "Alteración moderada",
                    "Alteración leve",
                    "Normal"),
            criterio("Estado general", "Riesgo de deterioro",
                    "Riesgo de muerte inmediato",
                    "Deterioro rápido",
                    "Inestable, requiere vigilancia continua",
                    "Estable con vigilancia",
                    "Estable y en recuperación"));

    private static Criterio criterio(String nombre, String ayuda, String... niveles) {
        java.util.ArrayList<Nivel> lista = new java.util.ArrayList<>();
        for (int i = 0; i < niveles.length; i++) {
            lista.add(new Nivel(niveles[i], i * PUNTOS_POR_NIVEL));
        }
        return new Criterio(nombre, ayuda, List.copyOf(lista));
    }

    /**
     * Suma los puntos. seleccion[i] es el nivel (0 a 4) elegido en el criterio i.
     * @throws IllegalArgumentException si falta algun criterio o un nivel esta fuera de rango
     */
    public static int total(int[] seleccion) {
        if (seleccion == null || seleccion.length != CRITERIOS.size()) {
            throw new IllegalArgumentException("Debe calificar los " + CRITERIOS.size() + " criterios.");
        }
        int suma = 0;
        for (int i = 0; i < seleccion.length; i++) {
            if (seleccion[i] < 0 || seleccion[i] >= NIVELES) {
                throw new IllegalArgumentException("Califique el criterio «" + CRITERIOS.get(i).nombre() + "».");
            }
            suma += CRITERIOS.get(i).niveles().get(seleccion[i]).puntos();
        }
        return suma;
    }

    /** Misma lectura rapida que Paciente.nivelUrgencia(). */
    public static String nivelUrgencia(int indice) {
        if (indice <= 25) return "Muy urgente";
        if (indice <= 50) return "Urgente";
        if (indice <= 75) return "Moderado";
        return "Bajo";
    }
}
