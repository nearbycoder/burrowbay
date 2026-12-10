using UnityEngine;

namespace BB
{
    /// Dust hanging in the air underground: tiny motes drifting through the lantern light, tinted by the stratum.
    /// Medium graphics and up; the Effects setting sets how many.
    public class Motes : MonoBehaviour
    {
        ParticleSystem ps;
        ParticleSystem.EmissionModule em;
        ParticleSystem.MainModule main;
        float showK, checkT;
        int cap = -1;

        public static void Make(Transform parent)
        {
            var mat = Resources.Load<Material>("Fx/Mote");
            if (!mat) return;
            var go = new GameObject("Motes");
            go.transform.SetParent(parent, false);
            var m = go.AddComponent<Motes>();
            m.ps = go.AddComponent<ParticleSystem>();
            m.ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);

            var main = m.main = m.ps.main;
            main.loop = true;
            main.playOnAwake = false;
            main.simulationSpace = ParticleSystemSimulationSpace.World;   // they stay put as you walk through them
            main.startLifetime = new ParticleSystem.MinMaxCurve(7, 11);
            main.startSpeed = 0;
            main.startSize = new ParticleSystem.MinMaxCurve(.03f, .07f);
            main.gravityModifier = -.0015f;                                // the faintest updraft
            main.maxParticles = 1;

            var shape = m.ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(8, 5, 8);

            var noise = m.ps.noise;
            noise.enabled = true;
            noise.strength = .12f;
            noise.frequency = .35f;
            noise.scrollSpeed = .08f;
            noise.quality = ParticleSystemNoiseQuality.Low;

            var col = m.ps.colorOverLifetime;
            col.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                      new[] { new GradientAlphaKey(0, 0), new GradientAlphaKey(1, .25f), new GradientAlphaKey(1, .7f), new GradientAlphaKey(0, 1) });
            col.color = g;

            m.em = m.ps.emission;
            m.em.rateOverTime = 0;

            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.renderMode = ParticleSystemRenderMode.Billboard;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.maxParticleSize = .02f;
            m.ps.Play();
        }

        void LateUpdate()
        {
            var g = Game.I;
            if (!g || !g.Cam || g.P == null) return;
            transform.SetPositionAndRotation(g.Cam.transform.position, Quaternion.identity);

            // how many: none on Low, more the higher the Effects setting
            checkT -= Time.deltaTime;
            if (checkT <= 0)
            {
                checkT = 1;
                int want = Gfx.Get(Gfx.O.Effects) switch { 0 => 0, 1 => 70, 2 => 140, _ => 260 };
                if (Lite.On) want = 0;
                if (want != cap) { cap = want; main.maxParticles = Mathf.Max(1, cap); }
            }

            // only underground, easing in over the first few metres
            float depth = g.P.Depth;
            showK = Mathf.MoveTowards(showK, cap > 0 && depth > 4 && g.Playing ? 1 : 0, Time.deltaTime * .5f);
            em.rateOverTime = cap * showK / 9f;
            var st = Content.At(depth);
            var tint = Color.Lerp(new Color(1, .9f, .75f), st.glow.maxColorComponent > 0 ? st.glow : st.fog, .35f);
            // near the top the sun's in the hole and they'd read as snow; they thicken as the light goes
            float deep = Mathf.Lerp(.2f, 1, Mathf.InverseLerp(4, 30, depth));
            main.startColor = new Color(tint.r, tint.g, tint.b, (.55f * showK + .05f) * deep);
        }
    }
}
