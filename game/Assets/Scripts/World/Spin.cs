using UnityEngine;

namespace BB
{
    /// Turns slowly and bobs a little: for exhibits on plinths.
    public class Spin : MonoBehaviour
    {
        public float degPerSec = 24, bob = .04f;
        Vector3 home; float phase;

        void Start() { home = transform.localPosition; phase = Random.value * 6.28f; }

        void Update()
        {
            transform.Rotate(0, degPerSec * Time.deltaTime, 0, Space.World);
            transform.localPosition = home + Vector3.up * (Mathf.Sin(Time.time * 1.3f + phase) * bob);
        }
    }
}
