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
        Vector3 sway, kick;
        float spin, bob;
        MaterialPropertyBlock mpb;

        public static void Make(Player p)
        {
            var go = new GameObject("ViewModel");
            go.transform.SetParent(p.cam.transform, false);
            I = go.AddComponent<ViewModel>();
            I.p = p;
            I.mpb = new MaterialPropertyBlock();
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
            I.Prep();
        }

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

        void LateUpdate()
        {
            if (!p) return;
            float dt = Time.deltaTime;
            gameObject.SetActive(true);
            bool show = Game.I.Playing && !Ui.Open;
            gun.gameObject.SetActive(show);
            if (!show) return;
            // sway with the look, bob with steps, kick with digging
            var look = In.Look;
            sway = Vector3.Lerp(sway, new Vector3(-look.x, -look.y, 0) * .0025f, dt * 8);
            float speed = new Vector2(p.cc.velocity.x, p.cc.velocity.z).magnitude;
            bob += dt * speed * 1.5f;
            var b = p.grounded && Settings.Bob ? new Vector3(Mathf.Cos(bob) * .012f, Mathf.Abs(Mathf.Sin(bob)) * .014f, 0) * Mathf.Clamp01(speed / 5) : Vector3.zero;
            float work = p.DigAmount;
            var shake = work > .05f ? Random.insideUnitSphere * .006f * work : Vector3.zero;
            kick = Vector3.Lerp(kick, new Vector3(0, 0, -.04f * work), dt * 12);
            transform.localPosition = basePos + sway + b + kick + shake + (Ui.Open ? Vector3.down * .3f : Vector3.zero);
            transform.localRotation = Quaternion.Euler(-work * 3 + sway.y * 200, sway.x * -200, 0);

            spin += dt * Mathf.Lerp(90, 2200, work);
            if (fan) fan.localRotation = Quaternion.Euler(spin, 0, 0);
            if (headObj && (Stats.Head.id == "auger" || Stats.Head.id == "quake")) headObj.localRotation = Quaternion.Euler(0, 0, spin * 1.4f);   // heads run along the muzzle's +Z
            tipLight.intensity = p.Digging && p.DigHit ? 1.2f + Random.value * .6f : 0;

            // the tool sounds
            string fam = Stats.Head.dig;
            Sfx.Loop(fam == "lance" ? "lance_loop" : fam == "drill" || fam == "quake" ? "drill_loop" : "tool_whir_loop", p.Digging ? .45f * Mathf.Max(.4f, work) : 0, null, .85f + work * .3f);
        }
    }
}
