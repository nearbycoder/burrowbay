using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// A townsperson made of rigid parts, animated by code: breathing, blinking, looking at you, talking with their hands.
    public class Npc : MonoBehaviour
    {
        public string Who;
        Transform head, torso, mouth, eyeL, eyeR, browL, browR, armL, armR, foreL, foreR, hips;
        readonly Dictionary<Transform, Quaternion> rest = new Dictionary<Transform, Quaternion>();
        Vector3 mouthScale = Vector3.one, eyeScale = Vector3.one, torsoScale = Vector3.one;
        float seed, blinkT, gestT;
        Quaternion headLook = Quaternion.identity;
        public bool Wave;

        public static Npc Make(string who, Vector3 at, float yaw)
        {
            var go = Lib.Spawn("char_" + who, at, Quaternion.Euler(0, yaw, 0), null, new Vector3(.6f, 1.7f, .4f), Body(who));
            go.name = "Npc_" + who;
            var n = go.AddComponent<Npc>();
            n.Who = who;
            return n;
        }

        static Color Body(string who) => who switch
        {
            "marge" => new Color(.95f, .5f, .5f), "dex" => new Color(.95f, .7f, .2f), "finch" => new Color(.6f, .5f, .8f),
            "juni" => new Color(.4f, .3f, .3f), "mayor" => new Color(.9f, .85f, .3f), "pike" => new Color(.2f, .35f, .6f),
            "pebble" => new Color(.5f, .45f, .4f), _ => Color.gray,
        };

        Transform Find(string n)
        {
            foreach (var t in GetComponentsInChildren<Transform>(true))
                if (t.name == n || t.name.EndsWith("_" + n) || t.name.StartsWith(n + "."))
                {
                    rest[t] = t.localRotation;
                    return t;
                }
            return null;
        }

        void Start()
        {
            seed = Random.value * 100;
            hips = Find("Hips"); torso = Find("Torso"); head = Find("Head"); mouth = Find("Mouth");
            eyeL = Find("EyeL"); eyeR = Find("EyeR"); browL = Find("BrowL"); browR = Find("BrowR");
            armL = Find("ArmL"); armR = Find("ArmR"); foreL = Find("ForearmL"); foreR = Find("ForearmR");
            if (mouth) mouthScale = mouth.localScale;
            if (eyeL) eyeScale = eyeL.localScale;
            if (torso) torsoScale = torso.localScale;
            blinkT = Random.Range(1f, 4f);
        }

        void LateUpdate()
        {
            var cam = Game.I ? Game.I.Cam : null;
            if (!cam) return;
            float d = Vector3.Distance(cam.transform.position, transform.position);
            if (d > 60) return;
            float t = Time.time + seed;
            var line = Talk.Current;
            bool talking = line != null && line.who == Who && Game.I.P.Depth < 3;
            float loud = talking ? Talk.Loudness : 0;

            // breathing
            if (torso) torso.localScale = Vector3.Scale(torsoScale, new Vector3(1, 1 + Mathf.Sin(t * 1.7f) * .012f, 1 + Mathf.Sin(t * 1.7f) * .015f));
            if (hips && rest.TryGetValue(hips, out var hr)) hips.localRotation = hr * Quaternion.Euler(0, Mathf.Sin(t * .6f) * 3, Mathf.Sin(t * .9f) * 1.5f);

            // look at you when you're close
            if (head && rest.TryGetValue(head, out var r0))
            {
                var want = Quaternion.identity;
                if (d < 9)
                {
                    var to = cam.transform.position - head.position;
                    var local = Quaternion.Inverse(transform.rotation) * to;
                    float yaw = Mathf.Clamp(Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg, -65, 65);
                    float pitch = Mathf.Clamp(-Mathf.Atan2(local.y, new Vector2(local.x, local.z).magnitude) * Mathf.Rad2Deg, -25, 25);
                    want = Quaternion.Euler(pitch, yaw, 0);
                }
                want *= Quaternion.Euler(Mathf.Sin(t * 2.3f) * (talking ? 4 : 1), 0, Mathf.Sin(t * 1.1f) * (talking ? 5 : 2));
                headLook = Quaternion.Slerp(headLook, want, Time.deltaTime * 5);
                head.localRotation = r0 * WorldToLocal(head, headLook);
            }

            // blink
            blinkT -= Time.deltaTime;
            float blink = blinkT < .12f ? .1f : 1;
            if (blinkT < 0) blinkT = Random.Range(1.8f, 5f);
            if (eyeL) eyeL.localScale = new Vector3(eyeScale.x, eyeScale.y * blink, eyeScale.z);
            if (eyeR) eyeR.localScale = new Vector3(eyeScale.x, eyeScale.y * blink, eyeScale.z);

            // mouth and brows follow the voice
            if (mouth) mouth.localScale = new Vector3(mouthScale.x * (1 + loud * .3f), mouthScale.y * (1 + loud * 2.6f), mouthScale.z);
            string mood = talking ? line.mood : "neutral";
            float brow = mood == "happy" || mood == "surprised" ? 1 : mood == "angry" ? -1 : 0;
            if (browL && rest.TryGetValue(browL, out var bl)) browL.localRotation = bl * Quaternion.Euler(0, 0, -brow * 12 - loud * 6);
            if (browR && rest.TryGetValue(browR, out var br)) browR.localRotation = br * Quaternion.Euler(0, 0, brow * 12 + loud * 6);

            // arms: idle sway, gestures while talking, a wave when you walk up
            gestT += Time.deltaTime * (talking ? 2.6f : .8f);
            float g = talking ? Mathf.PerlinNoise(gestT, seed) : 0;
            Arm(armL, -1, t, g, false);
            Arm(armR, 1, t, talking ? Mathf.PerlinNoise(seed, gestT) : 0, Wave && d < 7);
            if (foreL && rest.TryGetValue(foreL, out var fl)) foreL.localRotation = fl * Quaternion.Euler(-g * 40 - 8, 0, 0);
            if (foreR && rest.TryGetValue(foreR, out var fr)) foreR.localRotation = fr * Quaternion.Euler(-(Wave && d < 7 ? 70 + Mathf.Sin(t * 9) * 25 : g * 40) - 8, 0, 0);
        }

        void Arm(Transform a, float side, float t, float g, bool wave)
        {
            if (!a || !rest.TryGetValue(a, out var r)) return;
            var q = wave ? Quaternion.Euler(-150, 0, side * -10) : Quaternion.Euler(-g * 55 + Mathf.Sin(t * 1.3f + side) * 3, 0, side * (4 + g * 14));
            a.localRotation = r * q;
        }

        static Quaternion WorldToLocal(Transform t, Quaternion q) => q;
    }
}
