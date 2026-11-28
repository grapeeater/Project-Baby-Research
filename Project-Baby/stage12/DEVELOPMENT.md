# Stage XII development log

Written before the freeze. Gates (`b95d5f6`) unchanged. `s1`-`s3` were written by three separate
agents after that commit and have not been read or run by the implementation session.
Development used `alpha`, `beta`, `toddler` and Stage XI's `sealed` (now `oldsealed`),
lifetimes 50001-50006.

1. The arithmetic comparison language solved `alpha` and `oldsealed` but lost `beta` and `toddler`,
   which earlier learners solved. The earlier forms (ordering, number of differing attributes,
   value-to-value lookups) were added back. She also rebuilt dead explanations hundreds of times;
   she now rebuilds only when there is new proof.
2. On `oldsealed`, success on affected tasks after a change was 84% (G3 needs 85%). Conditional
   choice explanations were added. This alone changed nothing, because
3. a new context copied old rules as if established. Inherited rules are now separate "hints" that
   guide what to try and are never treated as fact. Affected success rose to 95%.

Development result after these: G1-G5, G7 and the G8 parts passed (unfamiliar gates evaluated on
`oldsealed`, familiar on `alpha`, `beta`, `toddler`). These numbers say nothing about `s1`-`s3`.
