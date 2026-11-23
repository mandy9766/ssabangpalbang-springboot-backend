import com.ssafy.ssabangpalbang.batch.matching.*;
import com.ssafy.ssabangpalbang.apartment.dataload.support.RoadAddressKey;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class AuditMatcher {
    static String[] read(String line) {
        return Arrays.stream(line.split("\t", -1)).map(x -> new String(Base64.getDecoder().decode(x), StandardCharsets.UTF_8)).toArray(String[]::new);
    }
    static String out(String... fields) {
        return String.join("\t", Arrays.stream(fields).map(x -> Base64.getEncoder().encodeToString(x.getBytes(StandardCharsets.UTF_8))).toList());
    }
    public static void main(String[] args) throws Exception {
        Path root = Path.of(args[0]);
        List<ApartmentMatchSnapshot.ApartmentRow> apartments = new ArrayList<>();
        List<String> apartmentKeys = new ArrayList<>();
        for (String line : Files.readAllLines(root.resolve("apartments.tsv"))) {
            String[] p = read(line);
            apartments.add(new ApartmentMatchSnapshot.ApartmentRow(Long.parseLong(p[0]),p[1],p[2],p[3],p[4],p[5]));
            apartmentKeys.add(out(p[0], RoadAddressKey.fromFullAddress(p[2]), ApartmentNameKey.of(p[1],p[3])));
        }
        ApartmentMatcher matcher = new ApartmentMatcher(ApartmentMatchSnapshot.of(apartments,List.of()));
        List<String> results = new ArrayList<>();
        for (String line : Files.readAllLines(root.resolve("trades.tsv"))) {
            String[] p = read(line);
            TradeMatchInput input = new TradeMatchInput(p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8],p[9]);
            MatchResult result = matcher.match(input);
            String road = RoadAddressKey.fromParts(p[7],p[8],p[9]);
            String name = ApartmentNameKey.of(p[4],p[3]);
            if (result instanceof MatchResult.Matched hit) {
                results.add(out(p[0],hit.method().name(),Long.toString(hit.apartmentId()),"",road,name));
            } else if (result instanceof MatchResult.Unmatched miss) {
                results.add(out(p[0],miss.reasonCode().name(),"",miss.detail(),road,name));
            }
        }
        Files.write(root.resolve("apartment-keys.tsv"),apartmentKeys);
        Files.write(root.resolve("match-results.tsv"),results);
        System.out.println("Actual Java matcher: apartments="+apartments.size()+", trades="+results.size()+", version="+ApartmentMatcher.MATCHER_VERSION);
    }
}
