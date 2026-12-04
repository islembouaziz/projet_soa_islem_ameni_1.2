import com.houseiq.ws.HousePricePrediction;
import com.houseiq.ws.HousePriceServiceImpl;
import java.lang.reflect.Method;

/** Isolated reproduction of JSON serialization/parsing defects, without HTTP. */
public class JsonProbe {
    public static void main(String[] args) throws Exception {
        HousePriceServiceImpl service = new HousePriceServiceImpl();
        HousePricePrediction house = new HousePricePrediction();
        house.setNeighborhood("A\"B");
        Method build = HousePriceServiceImpl.class.getDeclaredMethod("buildJsonBody", HousePricePrediction.class);
        build.setAccessible(true);
        System.out.println("ENCODE=" + build.invoke(service, house));
        Method parse = HousePriceServiceImpl.class.getDeclaredMethod("extractPredictedPrice", String.class);
        parse.setAccessible(true);
        System.out.println("EXPONENT=" + parse.invoke(service, "{\"predicted_price\":1.85e5}"));
        try {
            System.out.println("WHITESPACE=" + parse.invoke(service, "{\"predicted_price\" : 185000}"));
        } catch (Exception error) {
            System.out.println("WHITESPACE_ERROR=" + error.getCause().getMessage());
        }
    }
}
