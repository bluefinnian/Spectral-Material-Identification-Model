// Simulated EDS spectra with NIST's DTSA-II library (EPQ, public domain): bulk flat sample, analytical model plus bremsstrahlung.
// stdin:  name<TAB>beam_keV<TAB>nA_seconds<TAB>El=weight_fraction,El=...
// stdout: name<TAB>counts of 2048 channels of 10 eV, comma separated, Poisson noise added by EPQ
import gov.nist.microanalysis.EPQLibrary.*;
import gov.nist.microanalysis.EPQLibrary.Detector.EDSDetector;
import java.io.*;

public class DtsaSpectra {
   public static void main(String[] a) throws Exception {
      BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
      EDSDetector det = EDSDetector.createSDDDetector(2048, 10.0, 130.0);
      for (String ln; (ln = in.readLine()) != null;) {
         String[] f = ln.split("\t");
         String[] parts = f[3].split(",");
         Element[] el = new Element[parts.length];
         double[] w = new double[parts.length];
         for (int i = 0; i < parts.length; i++) {
            String[] kv = parts[i].split("=");
            el[i] = Element.byName(kv[0]);
            w[i] = Double.parseDouble(kv[1]);
         }
         SpectrumProperties p = new SpectrumProperties();
         p.setDetector(det);
         p.addAll(det.getProperties());
         p.setNumericProperty(SpectrumProperties.BeamEnergy, Double.parseDouble(f[1]));
         p.setNumericProperty(SpectrumProperties.FaradayBegin, 1.0);
         p.setNumericProperty(SpectrumProperties.LiveTime, Double.parseDouble(f[2]));
         ISpectrumData s = SpectrumUtils.addNoiseToSpectrum(SpectrumSimulator.Basic.generateSpectrum(new Composition(el, w), p, true), 1.0);
         StringBuilder b = new StringBuilder(f[0]).append('\t');
         for (int i = 0; i < s.getChannelCount(); i++)
            b.append(i > 0 ? "," : "").append((long) s.getCounts(i));
         System.out.println(b);
      }
   }
}
