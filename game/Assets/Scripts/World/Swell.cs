using UnityEngine;

namespace BB
{
    /// The sea's swell, the same sum as in Water.shader, and the boats and buoys that ride it.
    public class Swell : MonoBehaviour
    {
        public const float Sea = -.55f;   // where the water stands when it's calm
        public static float At(float x, float z)
        {
            float t = Time.time;   // what the shader calls _Time.y
            return Sea + (Mathf.Sin(x * .21f + t * 1.1f) * .16f + Mathf.Sin(z * .17f - t * .9f + x * .05f) * .2f + Mathf.Sin((x + z) * .53f + t * 2.1f) * .05f) * Mathf.Clamp01((-18 - z) / 24);
        }

        Vector3 home;
        Quaternion turn;
        float draft;

        /// Sets something afloat where it stands. The water comes up to `paint` metres below its pivot.
        public static void Float(GameObject go, float paint)
        {
            var s = go.AddComponent<Swell>();
            s.home = go.transform.position;
            s.turn = go.transform.rotation;
            s.draft = paint;
            if (go.GetComponentInChildren<Collider>()) go.AddComponent<Rigidbody>().isKinematic = true;   // you can land on it, and it moves
            foreach (var r in go.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;   // water shows none
            s.Update();
        }

        void Update()
        {
            if (Game.I && Game.I.Playing && Game.I.P.Depth > 4) return;   // nobody up there to see it
            const float e = 1.2f;
            float x = home.x, z = home.z;
            var up = new Vector3(At(x - e, z) - At(x + e, z), 2 * e, At(x, z - e) - At(x, z + e));
            transform.SetPositionAndRotation(new Vector3(x, At(x, z) + draft, z), Quaternion.FromToRotation(Vector3.up, up) * turn);
        }
    }
}
