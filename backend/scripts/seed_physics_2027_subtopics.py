import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database.connection import SessionLocal
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subtopic import Subtopic
VERSION_ID = 2
# Each entry: (topic_id, [(subtopic title, syllabus-aligned description), ...])
PLAN = {
19: [
("Moment of a force and torque", "Turning effect of a force, clockwise and anticlockwise moments, torque and SI and CGS units."),
("Equilibrium and principle of moments", "Translational and rotational equilibrium, conditions of equilibrium, principle of moments and simple numerical problems."),
("Centre of gravity", "Centre of gravity of regular bodies and irregular laminae; qualitative treatment only.")
],
20: [
("Uniform circular motion", "Circular motion at constant speed and the presence of acceleration."),
("Centripetal force", "Inward force associated with uniform circular motion; qualitative understanding."),
("Centrifugal and centripetal forces", "Differences between centrifugal and centripetal force, with simple examples.")
],
21: [
("Work done by a force", "Definition of work, W = FS cos theta, and special cases of zero and ninety degrees."),
("Energy and its units", "Energy as the capacity to do work, gravitational work W = mgh, and relations among joule, erg, calorie, kWh and eV."),
("Power and numerical applications", "Power as work done per unit time, SI and CGS units, kW, MW, GW and horsepower; simple numerical problems.")
],
22: [
("Forms of energy and transformations", "Chemical, mechanical, heat, electrical, nuclear, sound and light energy; common energy conversions."),
("Gravitational potential energy", "Gravitational potential energy U = mgh, derivation and examples."),
("Kinetic energy", "Kinetic energy K = 1/2 mv^2, derivation and translational, rotational and vibrational forms; numerical problems only for translational motion.")
],
23: [
("Machine terminology and efficiency", "Load, effort, mechanical advantage, velocity ratio, input work, output work and efficiency; relationships among MA, VR and efficiency."),
("Levers", "Principle of a lever; first, second and third class levers, examples, MA and VR, including examples from the human body."),
("Pulley systems", "Single fixed pulley, single movable pulley and block and tackle; MA, VR, efficiency and uses.")
],
24: [
("Principle of conservation of energy", "Statement and meaning of conservation of energy in physical processes."),
("Energy conservation in free fall", "Theoretical verification that the sum of potential and kinetic energy remains constant for a freely falling body; simple numerical problems."),
("Energy changes in a simple pendulum", "Qualitative explanation of energy conversion during oscillation of a simple pendulum.")
],
25: [
("Laws of refraction and refractive index", "Partial reflection and refraction, laws of refraction, refractive index and speed of light in common media."),
("Speed, wavelength and frequency during refraction", "Relationship V = f lambda and changes in speed, wavelength and frequency when light enters another medium."),
("Refraction through blocks and prisms", "Glass blocks, lateral displacement, undeviated passage, prism refraction, real and apparent depth, apparent bending of objects and simple numerical problems.")
],
26: [
("Critical angle", "Critical angle and its relationship with refractive index for light travelling from a denser to a rarer medium."),
("Conditions for total internal reflection", "Direction of travel, incidence angle and the conditions required for total internal reflection."),
("Prisms and applications of total internal reflection", "Ray diagrams for the specified 60-60-60, 60-30-90 and 45-45-90 degree prisms; right-angle prism deviations of 90 and 180 degrees; comparison with plane-mirror reflection.")
],
27: [
("Types and terminology of lenses", "Converging and diverging lenses; convex and concave lenses; principal axis, optical centre, centres of curvature, radii, foci and focal length."),
("Image formation by lenses", "Principal rays, ray diagrams, image location and characteristics for different object positions; scale drawings are not required."),
("Lens formula, magnification and power", "Sign convention, direct numerical problems using the lens formula, magnification from ray diagrams and simple numerical problems on lens power; magnifying glass treatment is qualitative and diagram-based.")
],
28: [
("Dispersion and visible spectrum", "Deviation through a triangular prism, dispersion of white light and dependence on wavelength."),
("Electromagnetic spectrum", "Names of electromagnetic radiations arranged in increasing wavelength; common properties and properties and uses of infrared and ultraviolet radiation."),
("Scattering of light", "Simple applications of scattering, including the blue appearance of the sky.")
],
29: [
("Reflection of sound waves", "Reflection of sound and the production and conditions for formation of echoes."),
("Echo calculations", "Simple numerical problems involving echo time, distance and speed of sound."),
("Applications of echoes and SONAR", "Uses of echoes by bats, dolphins, fishermen and in medical applications; basic principle of SONAR.")
],
30: [
("Natural and damped vibrations", "Meaning and simple examples of natural vibrations and damped vibrations."),
("Forced vibrations", "Meaning and simple applications of forced vibrations."),
("Resonance", "Resonance as a special case of forced vibrations, with meaning and simple applications.")
],
31: [
("Loudness and intensity", "Loudness, intensity, subjective and objective aspects, sound level and decibel as a unit only."),
("Pitch and frequency", "Relationship between pitch and frequency and examples of differences in pitch."),
("Quality, waveforms and noise pollution", "Quality of sound, waveform characteristics, examples and noise pollution.")
],
32: [
("Electric charge and electric current", "Electric charge, current as rate of flow of charge, their symbols and SI units."),
("Electric circuits and circuit symbols", "Cells, accumulators, keys, bulbs and resistance wires; open and closed circuits and basic circuit diagrams."),
("Conductors, insulators and current direction", "Conductors and insulators, conventional current and electron flow; qualitative detection of current using an ammeter or galvanometer.")
],
33: [
("Potential difference", "Potential difference as work done per unit charge, V = W/q, SI unit and simple numerical problems."),
("Resistance and factors affecting it", "Resistance, SI unit, factors affecting resistance and the concept of specific resistance or resistivity."),
("EMF and internal resistance", "Meaning of electromotive force, terminal potential difference and internal resistance; elementary treatment of superconductors.")
],
34: [
("Ohm's law and verification", "Statement of Ohm's law, V = IR, experimental verification, V-I graph and resistance from graph slope; ohmic and non-ohmic conductors."),
("Resistances in series", "Equivalent resistance of series combinations and derivation of the expression."),
("Resistances in parallel and networks", "Equivalent resistance of parallel combinations, derivation and simple resistor-network numerical problems.")
],
35: [
("Electrical power", "Power in electric circuits and relationships P = VI, P = I^2R and P = V^2/R."),
("Electrical energy", "Electrical work and energy, W = QV = VIt and equivalent expressions using resistance."),
("Electrical consumption and appliance ratings", "SI and commercial units, kWh, power ratings of common appliances, household energy consumption and simple numerical problems.")
],
36: [
("Household electrical supply and main circuit", "House wiring and ring system; live, neutral and earth wires; main circuit, power distribution and main switch."),
("Switches, fuses and circuit protection", "Fuse, MCB, earthing, two-way switches, staircase wiring and safety precautions."),
("Three-pin plugs, sockets and colour coding", "Three-pin plug and socket arrangement, conventional positions of live, neutral and earth connections and wire colour coding.")
],
37: [
("Magnetic effect of electric current", "Oersted's experiment, magnetic field around a straight wire and current loop, field lines and right-hand thumb rule; qualitative treatment."),
("Electromagnets, motor and Fleming's left-hand rule", "Uses of electromagnets, comparison with permanent magnets, Fleming's left-hand rule and a labelled DC motor sketch; working details are not required."),
("Electromagnetic induction, generator and transformer", "Elementary induction, Fleming's right-hand rule, AC generator sketch and energy transfer, household AC frequency, AC advantages and transformer types, coils and uses.")
],
38: [
("Heat capacity and temperature", "Heat and its units, temperature scales, heat capacity C = Q/delta T and its SI unit."),
("Specific heat capacity", "Specific heat capacity C = Q/(m delta T), SI unit and relation between heat capacity and specific heat capacity."),
("Principle of mixtures and calorimetry", "Heat lost equals heat gained under the stated ideal conditions, method of mixtures, high specific heat of water and simple numerical problems.")
],
39: [
("Change of state", "Changes between solid, liquid and gaseous states, with emphasis on the syllabus treatment of fusion."),
("Heating curve of water", "Interpretation of the heating curve and temperature behaviour during change of state."),
("Heat exchange during a phase change", "Qualitative understanding of heat absorbed or released during the specified change of state; do not add latent heat of vaporisation calculations.")
],
40: [
("Latent heat of fusion", "Meaning of latent heat and specific latent heat of fusion, with SI units."),
("Fusion and heat calculations", "Heat involved in melting or freezing using specific latent heat of fusion; simple numerical problems."),
("Everyday applications of latent heat", "Common physical phenomena involving latent heat of fusion.")
],
41: [
("Nuclear structure and radioactivity", "Qualitative nuclear structure, atomic number, mass number and spontaneous radioactive disintegration."),
("Alpha, beta and gamma radiation", "Nature and properties of alpha, beta and gamma radiation and changes in the nucleus; one equation each for alpha and beta decay showing changes in atomic and mass numbers."),
("Background radiation, uses and safety", "Background radiation, radioisotopes, X-rays, harmful effects, radioactive fallout, safety precautions and safe disposal of radioactive waste.")
],
42: [
("Nuclear fission", "Basic introduction to nuclear fission and representative nuclear equations."),
("Nuclear fusion", "Basic introduction to nuclear fusion and representative nuclear equations."),
("Nuclear energy and responsible use", "Qualitative understanding of energy released in nuclear reactions, applications and the importance of safety and responsible waste management.")
]
}
db = SessionLocal()
try:
    subject = db.query(Subject).filter(Subject.id == 2, Subject.name == "Physics").one_or_none()
    version = db.query(SyllabusVersion).filter(
        SyllabusVersion.id == VERSION_ID,
        SyllabusVersion.subject_id == 2
    ).one_or_none()
    if subject is None or version is None:
        raise RuntimeError("Physics subject or 2027 syllabus version ID 2 was not found.")
    rows = db.query(Topic, Chapter).join(
        Chapter, Topic.chapter_id == Chapter.id
    ).filter(Chapter.syllabus_version_id == VERSION_ID).all()
    topic_ids = {topic.id for topic, chapter in rows}
    if topic_ids != set(PLAN):
        raise RuntimeError(
            f"Topic manifest mismatch. Database IDs: {sorted(topic_ids)}; "
            f"planned IDs: {sorted(PLAN)}. No changes made."
        )
    inserted = 0
    skipped = 0
    for topic_id, entries in PLAN.items():
        topic = next(t for t, c in rows if t.id == topic_id)
        existing = {
            s.subtopic_number: s
            for s in db.query(Subtopic).filter(Subtopic.topic_id == topic_id).all()
        }
        for number, (title, description) in enumerate(entries, start=1):
            if number in existing:
                if existing[number].title != title:
                    raise RuntimeError(
                        f"Conflict at topic {topic_id}, subtopic {number}: "
                        f"existing title '{existing[number].title}', planned '{title}'."
                    )
                skipped += 1
                continue
            db.add(Subtopic(
                topic_id=topic_id,
                subtopic_number=number,
                title=title,
                description=description
            ))
            inserted += 1
    db.commit()
    total = db.query(Subtopic).join(
        Topic, Subtopic.topic_id == Topic.id
    ).join(
        Chapter, Topic.chapter_id == Chapter.id
    ).filter(Chapter.syllabus_version_id == VERSION_ID).count()
    expected = sum(len(entries) for entries in PLAN.values())
    print("\nPHYSICS 2027 SUBTOPIC SEED SUCCESSFUL")
    print("Physics topics checked:", len(PLAN))
    print("Planned subtopics:", expected)
    print("New subtopics inserted:", inserted)
    print("Existing subtopics skipped:", skipped)
    print("Total Physics 2027 subtopics:", total)
    if total != expected:
        raise RuntimeError(f"Expected {expected} Physics subtopics, found {total}.")
except Exception:
    db.rollback()
    raise
finally:
    db.close()
