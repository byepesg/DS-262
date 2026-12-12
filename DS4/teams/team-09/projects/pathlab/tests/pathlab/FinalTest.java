package pathlab;

import java.nio.file.*;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Valida instrumentación y geometría/costo en familias nuevas. */
public final class FinalTest {
    public static void main(String[] args) throws Exception {
        int runs=0;
        Set<String> openEndpoints = new HashSet<>();
        Set<String> disconnectedEndpoints = new HashSet<>();
        Path tmp=Files.createTempFile("pathlab-final", ".txt");
        try {
            for(long seed=2622026;seed<2622036;seed++) {
                for(String family: List.of("abierto","obstaculos15","obstaculos30","ponderado","desconectado")) {
                    for(int n: new int[]{5,30,100,200}) {
                        Files.writeString(tmp, Experiment.generate(family,n,seed));
                        GridMap map=GridMap.load(tmp);
                        if(n==100 && family.equals("abierto")) openEndpoints.add(map.start()+":"+map.end());
                        if(n==100 && family.equals("desconectado")) disconnectedEndpoints.add(map.start()+":"+map.end());
                        for(String algorithm: family.equals("ponderado") ? List.of("Dijkstra","A*") : List.of("BFS","Dijkstra","A*")) {
                            SearchResult r=Experiment.run(map,algorithm);
                            if(r.peakFrontier()<1 || r.peakFrontier()>r.frontierCapacity() || r.explored()>n*n) throw new AssertionError("Instrumentación incorrecta");
                            if(r.found()==family.equals("desconectado")) throw new AssertionError("Conectividad");
                            if(r.found()) {
                                List<Position> path=r.path();
                                if(!path.get(0).equals(map.start()) || !path.get(path.size()-1).equals(map.end())) throw new AssertionError("Extremos");
                                long cost=0;
                                for(int i=1;i<path.size();i++) {
                                    Position a=path.get(i-1), b=path.get(i);
                                    if(!map.isWalkable(b) || Math.abs(a.row()-b.row())+Math.abs(a.col()-b.col())!=1) throw new AssertionError("Geometría");
                                    cost+=map.costToEnter(b);
                                }
                                if(cost!=r.totalCost()) throw new AssertionError("Costo");
                                int manhattan=Math.abs(map.start().row()-map.end().row())+Math.abs(map.start().col()-map.end().col());
                                if(!family.equals("ponderado") && r.steps()!=manhattan) throw new AssertionError("Óptimo unitario");
                            } else if(r.totalCost()!=-1 || r.steps()!=-1) throw new AssertionError("Sin ruta");
                            runs++;
                        }
                    }
                }
            }
            if(openEndpoints.size()<2 || disconnectedEndpoints.size()<2) throw new AssertionError("Los extremos no varían entre semillas");
        } finally {Files.deleteIfExists(tmp);}
        System.out.println("OK: "+runs+" ejecuciones en 10 semillas con validación de rutas, conectividad e instrumentación.");
    }
}
