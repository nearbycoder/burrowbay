using UnityEngine;

namespace BB
{
    /// Old Bess, the dig-gun in your hands: sways, kicks, spins her fan and glows while she works.
    [DefaultExecutionOrder(30)]
    public class ViewModel : MonoBehaviour
    {
        public static ViewModel I;
        Player p;
        Transform gun, fan, muzzle, headObj;
        Renderer[] glows;
        Light tipLight;
        Vector3 basePos = new Vector3(.22f, -.22f, .38f);
        Vector3 sway, kick, kickV;     // the kick is a spring every bite hits, so you feel each one land
        float spin, bob, twist, twistV;
        Transform beam;                // the Thermal Lance's line of heat
        Light hot;

        public static void Make(Player p)
        {
            var go = new GameObject("ViewModel");
            go.transform.SetParent(p.cam.transform, false);
            I = go.AddComponent<ViewModel>();
            I.p = p;
            p.OnDig += I.Bitten;
            I.gun = Lib.Spawn("dig_gun", Vector3.zero, Quaternion.identity, go.transform, new Vector3(.12f, .14f, .5f), new Color(1, .5f, .4f)).transform;
            I.gun.localPosition = Vector3.zero;
            I.gun.localRotation = Quaternion.Euler(3, -16, 0);   // muzzle already faces +Z; angle it in so you see Old Bess's flank and the head
            I.gun.localScale = Vector3.one * .62f;
            foreach (var t in I.gun.GetComponentsInChildren<Transform>())
            {
                if (t.name.StartsWith("Fan")) I.fan = t;
                if (t.name.StartsWith("Muzzle")) I.muzzle = t;
            }
            if (!I.muzzle) { I.muzzle = new GameObject("Muzzle").transform; I.muzzle.SetParent(I.gun, false); I.muzzle.localPosition = new Vector3(0, 0, -.28f); }
            I.tipLight = new GameObject("Tip").AddComponent<Light>();
            I.tipLight.transform.SetParent(I.muzzle, false);
            I.tipLight.type = LightType.Point; I.tipLight.range = 2.5f; I.tipLight.intensity = 0; I.tipLight.color = new Color(1, .7f, .4f); I.tipLight.shadows = LightShadows.None;
            Refresh();
        }

        /// Swaps the head on the front when you buy or equip one.
        public static void Refresh()
        {
            if (!I) return;
            if (I.headObj) Destroy(I.headObj.gameObject);
            var h = Stats.Head;
            I.headObj = Lib.Spawn("head_" + h.id, I.muzzle.position, I.muzzle.rotation, I.muzzle, new Vector3(.1f, .1f, .16f), new Color(.75f, .75f, .8f)).transform;
            I.headObj.localPosition = Vector3.zero;
            I.headObj.localRotation = Quaternion.identity;
            I.headObj.localScale *= 1.15f + .13f * (Game.S.HeadSize(h.id) - 1);   // every "Wider" shows on the gun
            I.Prep();
        }

        /// A new head gets a proper look once the shop is shut: the gun comes up, turns it to the light and gives it a spin.
        public static void Flaunt() { if (I) I.flaunt = Flair; }
        const float Flair = 1.3f;
        float flaunt;

        void Prep()
        {
            var list = new System.Collections.Generic.List<Renderer>();
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                r.receiveShadows = false;
                foreach (var m in r.materials) if (m.HasProperty("_VM")) m.SetFloat("_VM", 1);
                foreach (var c in r.GetComponents<Collider>()) Destroy(c);
                if (r.name.StartsWith("Glow")) list.Add(r);
            }
            glows = list.ToArray();
        }

        /// A bite landed (or bounced off): the gun jumps back in your hands.
        void Bitten(Ground.Dug res, Vector3 at)
        {
            bool bounced = res.Removed < 3 && (res.TooHard || res.Sealed);
            float hit = bounced ? 1.5f : Mathf.Clamp(.55f + res.Removed * .0012f, .55f, 1.25f);
            kickV += new Vector3(Random.Range(-.12f, .12f), .22f, -1.15f) * hit;
            twistV += Random.Range(-1f, 1f) * 120 * hit;
            if (bounced) Vfx.Sparks(p.DigPoint, 7);
        }

        void LateUpdate()
        {
            if (!p) return;
            float dt = Time.deltaTime;
            gameObject.SetActive(true);
            bool show = Game.I.Playing && !Ui.Open;
            gun.gameObject.SetActive(show);
            if (!show) { Lance(false); return; }
            // sway with the look, bob with steps, kick with digging, lift a little as you fall
            var look = In.Look;
            sway = Vector3.Lerp(sway, new Vector3(-look.x, -look.y, 0) * .0025f, 1 - Mathf.Exp(-dt * 8));
            bob += dt * p.Pace * 1.5f;
            var b = p.grounded && Settings.Bob ? new Vector3(Mathf.Cos(bob) * .012f, Mathf.Abs(Mathf.Sin(bob)) * .014f, 0) * Mathf.Clamp01(p.Pace / 5) : Vector3.zero;
            float work = p.DigAmount;
            for (float t = Mathf.Min(dt, .1f); t > 0; t -= .008f)
            {
                float h = Mathf.Min(t, .008f);
                kickV += (-kick * 420 - kickV * 26) * h;
                kick += kickV * h;
                twistV += (-twist * 380 - twistV * 24) * h;
                twist += twistV * h;
            }
            kick = Vector3.ClampMagnitude(kick, .11f);
            var shake = work > .05f ? Random.insideUnitSphere * .003f * work : Vector3.zero;
            float air = p.grounded ? 0 : Mathf.Clamp(-p.vel.y * .0035f, -.03f, .05f);
            lift = Mathf.Lerp(lift, air - (p.Scrambling ? .1f : 0) - (p.Ducked ? .02f : 0), 1 - Mathf.Exp(-dt * 10));
            transform.localPosition = basePos + sway + b + kick + shake + Vector3.up * lift;
            transform.localRotation = Quaternion.Euler(-work * 2 + kick.z * 70 + sway.y * 200, sway.x * -200, twist + sway.x * 90);

            float whirl = 0;
            if (flaunt > 0)
            {
                if (flaunt >= Flair) Sfx.Play("tool_spinup", null, .5f, 1.15f);
                if (p.Digging) flaunt = Mathf.Min(flaunt, .18f);   // too keen to look at it
                flaunt -= dt;
                float k = Mathf.Clamp01(1 - flaunt / Flair), up = Mathf.SmoothStep(0, 1, Mathf.Clamp01(k * 4)) * Mathf.SmoothStep(0, 1, Mathf.Clamp01((1 - k) * 3));
                transform.localPosition += new Vector3(-.04f, .085f, .05f) * up;
                transform.localRotation *= Quaternion.Euler(-14 * up, -42 * up, 10 * up);
                whirl = (1 - Mathf.Pow(1 - k, 3)) * 1080;
                tipLight.intensity = 2.2f * up;
            }

            spin += dt * Mathf.Lerp(90, 2200, work);
            if (fan) fan.localRotation = Quaternion.Euler(spin, 0, 0);
            string id = Stats.Head.id;
            if (headObj) headObj.localRotation = Quaternion.Euler(0, 0, (id == "auger" || id == "quake" ? spin * 1.4f : 0) + whirl);   // heads run along the muzzle's +Z
            if (flaunt <= 0) tipLight.intensity = p.Digging && p.DigHit ? 1.2f + Random.value * .6f : 0;
            Lance(id == "lance" && p.Digging);

            // the tool sounds
            string fam = Stats.Head.dig;
            Sfx.Loop(fam == "lance" ? "lance_loop" : fam == "drill" || fam == "quake" ? "drill_loop" : "tool_whir_loop", p.Digging ? .45f * Mathf.Max(.4f, work) : 0, null, .85f + work * .2f + p.Wind * .3f);
        }
        float lift;

        void Lance(bool on)
        {
            if (!on) { if (beam) beam.gameObject.SetActive(false); return; }
            if (!beam)
            {
                beam = GameObject.CreatePrimitive(PrimitiveType.Cylinder).transform;
                beam.name = "Beam";
                Destroy(beam.GetComponent<Collider>());
                var m = new Material(Shader.Find("BB/Glint"));
                m.SetColor("_Color", new Color(3.2f, 1.1f, .35f));
                m.SetFloat("_ZTest", (float)UnityEngine.Rendering.CompareFunction.LessEqual);
                m.SetFloat("_Fill", .9f);
                var r = beam.GetComponent<Renderer>();
                r.sharedMaterial = m;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                hot = new GameObject("Hot").AddComponent<Light>();
                hot.transform.SetParent(beam, true);
                hot.type = LightType.Point; hot.range = 5; hot.color = new Color(1, .5f, .2f); hot.shadows = LightShadows.None;
            }
            beam.gameObject.SetActive(true);
            var from = muzzle.position + p.head.forward * .12f;
            var to = p.DigHit ? p.DigPoint : p.cam.transform.position + p.head.forward * Stats.Reach;
            beam.position = (from + to) / 2;
            beam.rotation = Quaternion.FromToRotation(Vector3.up, to - from);
            float w = .022f + Random.value * .012f;
            beam.localScale = new Vector3(w, Mathf.Max(.01f, Vector3.Distance(from, to) / 2), w);
            hot.transform.position = to - p.head.forward * .25f;
            hot.intensity = p.DigHit ? 2.6f + Random.value * 1.4f : 0;
        }
    }
}
