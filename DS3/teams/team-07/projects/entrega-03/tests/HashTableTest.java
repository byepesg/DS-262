public class HashTableTest
{
    /** Llave con el mismo hash que todas las demás: obliga a encadenar en una sola casilla. */
    private static class CollidingKey implements Comparable<CollidingKey>
    {
        private final int id;

        CollidingKey(int id) {
            this.id = id;
        }

        @Override
        public int compareTo(CollidingKey other) {
            return Integer.compare(id, other.id);
        }

        @Override
        public boolean equals(Object o) {
            return o instanceof CollidingKey && ((CollidingKey) o).id == id;
        }

        @Override
        public int hashCode() {
            return 42;
        }
    }

    public static void run() {
        basicOperations();
        resizing();
        collisions();
    }

    private static void basicOperations() {
        HashTable<String, Integer> table = new HashTable<>();
        TestRunner.check(table.isEmpty() && table.get("a") == null && !table.remove("a"), "tabla hash vacía");
        table.put("a", 1);
        table.put("a", 2);
        TestRunner.check(table.size() == 1 && table.get("a") == 2, "put con llave repetida reemplaza el valor en la tabla hash");
        TestRunner.check(table.containsKey("a") && !table.containsKey("b"), "containsKey distingue llaves presentes y ausentes");
        TestRunner.check(table.get(null) == null && !table.remove(null), "buscar o quitar la llave nula no falla");
        TestRunner.checkThrows(() -> table.put(null, 1), "put con llave nula en la tabla hash lanza excepción");
    }

    private static void resizing() {
        HashTable<String, Integer> table = new HashTable<>();
        for (int i = 0; i < 10000; i++) table.put("e" + i, i);
        boolean found = true;
        for (int i = 0; i < 10000; i++) found &= Integer.valueOf(i).equals(table.get("e" + i));
        TestRunner.check(found && table.size() == 10000, "10000 llaves se recuperan después de redimensionar");
        TestRunner.check(table.size() <= 0.75 * table.capacity(), "factor de carga máximo 0.75");
        TestRunner.check(table.longestChain() <= 10, "lista más larga con 10000 llaves: " + table.longestChain());
        TestRunner.check(table.values().size() == 10000, "values devuelve todos los valores");
    }

    private static void collisions() {
        HashTable<CollidingKey, Integer> table = new HashTable<>();
        for (int i = 0; i < 20; i++) table.put(new CollidingKey(i), i);
        TestRunner.check(table.longestChain() == 20, "llaves con el mismo hash quedan en una sola lista");
        TestRunner.check(table.get(new CollidingKey(13)) == 13, "get recorre la lista de la casilla");
        // Las entradas se insertan al principio: 19 es la cabeza y 0 la cola.
        boolean removed = table.remove(new CollidingKey(19))
                && table.remove(new CollidingKey(10))
                && table.remove(new CollidingKey(0));
        TestRunner.check(removed && table.size() == 17, "remove de la cabeza, la mitad y el final de una lista");
        boolean rest = true;
        for (int i = 1; i < 19; i++)
            if (i != 10) rest &= table.containsKey(new CollidingKey(i));
        TestRunner.check(rest && !table.containsKey(new CollidingKey(10)), "las demás llaves de la lista siguen presentes");
    }
}
