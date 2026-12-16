"""
Hand-curated character dictionary for *Anne of Green Gables* (1908).

DESIGN CHOICE: a curated alias dictionary rather than statistical NER.
Portfolio 1 used NER; here the question is relational, and the main
failure mode of off-the-shelf NER on this novel is not *finding* names but
*resolving* them ("Miss Barry" is Diana's great-aunt, "Mrs. Barry" is her
mother, "Mr. Cuthbert" is Matthew, "Gil" is Gilbert). A dictionary makes
every one of those identity decisions explicit, inspectable and arguable.

Rules
-----
* A node is a NAMED person who exists in the story world (incl. the dead,
  e.g. Anne's parents). Excluded: imaginary friends (Katie Maurice,
  Violetta), characters inside Anne's stories or games (Cordelia,
  Geraldine, Elaine, Lancelot), historical/literary figures, unnamed
  people ("the stationmaster", "the doctor").
* Aliases are matched longest-first; once a span is claimed it cannot be
  claimed again (so "Miss Barry" never also counts as "Mrs. Barry").
* Ambiguous bare forms are NOT matched (bare "Barry", "Andrews", "Sloane",
  "Mr. Andrews", "Cuthberts"). This trades recall for precision.
* gender is coded from honorifics/names and checked automatically against
  pronouns (see pipeline.gender_check). group is my reading-based label of
  the social sphere where the character mainly appears; it is used only
  for colouring the visualisation, never for computing metrics.
"""

CHARACTERS = [
    # id, display name, gender, group, aliases
    ("anne", "Anne Shirley", "F", "Green Gables", ["Miss Anne Shirley", "Anne Shirley", "Miss Shirley", "Miss Anne", "Anne"]),
    ("marilla", "Marilla Cuthbert", "F", "Green Gables", ["Miss Marilla Cuthbert", "Marilla Cuthbert", "Miss Cuthbert", "Aunt Marilla", "Marilla"]),
    ("matthew", "Matthew Cuthbert", "M", "Green Gables", ["Mr. Matthew Cuthbert", "Matthew Cuthbert", "Mr. Cuthbert", "Matthew"]),
    ("jerry", "Jerry Buote", "M", "Green Gables", ["Jerry Buote", "Jerry"]),

    ("rachel", "Rachel Lynde", "F", "Avonlea adults", ["Mrs. Rachel Lynde", "Rachel Lynde", "Mrs. Rachel", "Mrs. Lynde", "Rachel"]),
    ("thomas_lynde", "Thomas Lynde", "M", "Avonlea adults", ["Thomas Lynde"]),

    ("diana", "Diana Barry", "F", "Barry family", ["Diana Barry", "Diana"]),
    ("mrs_barry", "Mrs. Barry", "F", "Barry family", ["Mrs. Barry"]),
    ("mr_barry", "Mr. Barry", "M", "Barry family", ["Mr. Barry"]),
    ("josephine", "Josephine Barry", "F", "Barry family", ["Miss Josephine Barry", "Josephine Barry", "Aunt Josephine", "Miss Barry"]),
    ("minnie_may", "Minnie May Barry", "F", "Barry family", ["Minnie May"]),
    ("mary_joe", "Young Mary Joe", "F", "Barry family", ["Young Mary Joe", "Mary Joe"]),

    ("gilbert", "Gilbert Blythe", "M", "School", ["Gilbert Blythe", "Gilbert", "Gil"]),
    ("john_blythe", "John Blythe", "M", "Avonlea adults", ["John Blythe"]),
    ("jane", "Jane Andrews", "F", "School", ["Jane Andrews", "Jane"]),
    ("ruby", "Ruby Gillis", "F", "School", ["Ruby Gillis", "Ruby"]),
    ("josie", "Josie Pye", "F", "School", ["Josie Pye", "Josie"]),
    ("gertie", "Gertie Pye", "F", "School", ["Gertie Pye", "Gertie"]),
    ("charlie", "Charlie Sloane", "M", "School", ["Charlie Sloane", "Charlie"]),
    ("moody", "Moody Spurgeon MacPherson", "M", "School", ["Moody Spurgeon MacPherson", "Moody Spurgeon Macpherson", "Moody Spurgeon", "Moody"]),
    ("prissy", "Prissy Andrews", "F", "School", ["Prissy Andrews", "Prissy"]),
    ("tillie", "Tillie Boulter", "F", "School", ["Tillie Boulter", "Tillie"]),
    ("carrie", "Carrie Sloane", "F", "School", ["Carrie Sloane", "Carrie"]),
    ("julia_bell", "Julia Bell", "F", "School", ["Julia Bell", "Julia"]),
    ("minnie_andrews", "Minnie Andrews", "F", "School", ["Minnie Andrews"]),
    ("minnie_macpherson", "Minnie MacPherson", "F", "School", ["Minnie MacPherson", "Minnie Macpherson"]),
    ("sophia_sloane", "Sophia Sloane", "F", "School", ["Sophia Sloane"]),
    ("sara_gillis", "Sara Gillis", "F", "School", ["Sara Gillis"]),
    ("emily_gillis", "Emily Gillis", "F", "School", ["Emily Gillis"]),
    ("emily_clay", "Emily Clay", "F", "School", ["Emily Clay"]),
    ("mary_alice_bell", "Mary Alice Bell", "F", "School", ["Mary Alice Bell"]),
    ("alice_bell", "Alice Bell", "F", "School", ["Alice Bell"]),
    ("alice_andrews", "Alice Andrews", "F", "School", ["Alice Andrews"]),
    ("billy_andrews", "Billy Andrews", "M", "School", ["Billy Andrews", "Billy"]),
    ("malcolm_andrews", "Malcolm Andrews", "M", "School", ["Malcolm Andrews", "Malcolm"]),
    ("tommy_sloane", "Tommy Sloane", "M", "School", ["Tommy Sloane"]),
    ("sam_boulter", "Sam Boulter", "M", "School", ["Sam Boulter"]),
    ("arty_gillis", "Arty Gillis", "M", "School", ["Arty Gillis", "Arty"]),
    ("jimmy_glover", "Jimmy Glover", "M", "School", ["Jimmy Glover"]),
    ("ned_wright", "Ned Wright", "M", "School", ["Ned Wright"]),
    ("rob_wright", "Rob Wright", "M", "School", ["Rob Wright"]),
    ("bessie_wright", "Bessie Wright", "F", "School", ["Bessie Wright", "Bessie"]),
    ("lizzie_wright", "Lizzie Wright", "F", "School", ["Lizzie Wright"]),
    ("mamie_wilson", "Mamie Wilson", "F", "School", ["Mamie Wilson"]),
    ("ella_may", "Ella May MacPherson", "F", "School", ["Ella May MacPherson", "Ella May Macpherson", "Ella May"]),
    ("bertha_sampson", "Bertha Sampson", "F", "School", ["Bertha Sampson"]),
    ("mr_phillips", "Mr. Phillips", "M", "School", ["Mr. Phillips"]),
    ("miss_stacy", "Miss Stacy", "F", "School", ["Miss Muriel Stacy", "Miss Stacy"]),

    ("mrs_allan", "Mrs. Allan", "F", "Church", ["Mrs. Allan"]),
    ("mr_allan", "Mr. Allan", "M", "Church", ["Mr. Allan"]),
    ("mr_bentley", "Mr. Bentley", "M", "Church", ["Mr. Bentley"]),
    ("mr_bell", "Mr. Bell (superintendent)", "M", "Church", ["Mr. Superintendent Bell", "Superintendent Bell", "Mr. Bell"]),
    ("mrs_bell", "Mrs. Bell (superintendent's wife)", "F", "Church", ["Mrs. Superintendent Bell"]),
    ("miss_rogerson", "Miss Rogerson", "F", "Church", ["Miss Rogerson"]),
    ("myrtle_bell", "Myrtle Bell", "F", "Avonlea adults", ["Myrtle Bell"]),

    ("mr_harmon_andrews", "Harmon Andrews", "M", "Avonlea adults", ["Mr. Harmon Andrews", "Harmon Andrews"]),
    ("william_blair", "William Blair", "M", "Avonlea adults", ["William J. Blair", "William Blair"]),
    ("doctor_blair", "Doctor Blair", "M", "Avonlea adults", ["Doctor Blair"]),
    ("miss_harris", "Lucilla Harris", "F", "Avonlea adults", ["Miss Lucilla Harris", "Lucilla Harris", "Miss Harris"]),
    ("john_sadler", "John Sadler", "M", "Avonlea adults", ["John Sadler", "Mr. Sadler"]),
    ("mrs_chester_ross", "Mrs. Chester Ross", "F", "Avonlea adults", ["Mrs. Chester Ross"]),
    ("mrs_evans", "Mrs. Evans", "F", "Avonlea adults", ["Mrs. Evans"]),

    ("mrs_spencer", "Mrs. Alexander Spencer", "F", "Before Avonlea", ["Mrs. Alexander Spencer", "Mrs. Spencer"]),
    ("robert_spencer", "Robert Spencer", "M", "Before Avonlea", ["Robert Spencer"]),
    ("flora_jane", "Flora Jane Spencer", "F", "Before Avonlea", ["Flora Jane"]),
    ("lily_jones", "Lily Jones", "F", "Before Avonlea", ["Lily Jones"]),
    ("mrs_blewett", "Mrs. Peter Blewett", "F", "Before Avonlea", ["Mrs. Peter Blewett", "Mrs. Blewett", "Mrs. Peter"]),
    ("mrs_thomas", "Mrs. Thomas", "F", "Before Avonlea", ["Mrs. Thomas"]),
    ("mrs_hammond", "Mrs. Hammond", "F", "Before Avonlea", ["Mrs. Hammond"]),
    ("mr_hammond", "Mr. Hammond", "M", "Before Avonlea", ["Mr. Hammond"]),
    ("walter_shirley", "Walter Shirley", "M", "Before Avonlea", ["Walter Shirley", "Walter"]),
    ("bertha_shirley", "Bertha Shirley", "F", "Before Avonlea", ["Bertha Shirley"]),

    ("stella", "Stella Maynard", "F", "Queen's", ["Stella Maynard", "Stella"]),
    ("priscilla", "Priscilla Grant", "F", "Queen's", ["Priscilla Grant"]),
    ("frank_stockley", "Frank Stockley", "M", "Queen's", ["Frank Stockley"]),
]


# Phrases where a name is used generically, not for a character.
# They are blanked out before matching. Found by the alias audit
# (out/alias_audit.csv) — "Jane or Mary" is Matthew's example of a sensible name (ch. 2).
STOP_PHRASES = ["Jane or Mary"]

# A possessive name followed by one of these nouns names a PLACE or
# property ("Mr. Bell's woods", "Harmon Andrews' field", "William Blair's
# store"), not the person acting. Such mentions are skipped.
# Added after round-1 validation found two edges created this way.
PLACE_NOUNS = ["woods", "wood", "field", "fields", "store", "pasture", "lane",
               "birch", "grove", "house", "farm", "place", "hollow", "pond",
               "orchard", "back", "yard", "kitchen", "hill", "road", "brook"]
