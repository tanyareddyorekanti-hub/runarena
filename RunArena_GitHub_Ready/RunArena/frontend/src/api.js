const API_BASE = '';

export async function api(path, options = {}, token = null) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof payload === 'object' && payload ? (payload.detail || payload.message) : payload;
    throw new Error(message || `Request failed (${response.status})`);
  }
  return payload;
}

export const templates = {
  python: `n, target = map(int, input().split())\nnums = list(map(int, input().split()))\n\nseen = {}\nfor i, value in enumerate(nums):\n    need = target - value\n    if need in seen:\n        print(seen[need], i)\n        break\n    seen[value] = i\n`,
  cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n\n    int n, target;\n    cin >> n >> target;\n    vector<int> a(n);\n    for (int &x : a) cin >> x;\n\n    unordered_map<int, int> seen;\n    for (int i = 0; i < n; ++i) {\n        int need = target - a[i];\n        if (seen.count(need)) {\n            cout << seen[need] << " " << i << "\\n";\n            return 0;\n        }\n        seen[a[i]] = i;\n    }\n    return 0;\n}\n`,
  java: `import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        int n = sc.nextInt();\n        int target = sc.nextInt();\n        int[] nums = new int[n];\n        for (int i = 0; i < n; i++) nums[i] = sc.nextInt();\n\n        Map<Integer, Integer> seen = new HashMap<>();\n        for (int i = 0; i < n; i++) {\n            int need = target - nums[i];\n            if (seen.containsKey(need)) {\n                System.out.println(seen.get(need) + " " + i);\n                return;\n            }\n            seen.put(nums[i], i);\n        }\n    }\n}\n`,
};

const problemSolutions = {
  'maximum-subarray': {
    python: `n = int(input())\nnums = list(map(int, input().split()))\n\ncurrent = best = nums[0]\nfor value in nums[1:]:\n    current = max(value, current + value)\n    best = max(best, current)\n\nprint(best)\n`,
    cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    ios::sync_with_stdio(false);\n    cin.tie(nullptr);\n\n    int n; cin >> n;\n    long long current = 0, best = LLONG_MIN;\n    for (int i = 0; i < n; ++i) {\n        long long x; cin >> x;\n        current = (i == 0) ? x : max(x, current + x);\n        best = max(best, current);\n    }\n    cout << best << '\\n';\n}\n`,
    java: `import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        int n = sc.nextInt();\n        long current = 0, best = Long.MIN_VALUE;\n        for (int i = 0; i < n; i++) {\n            long x = sc.nextLong();\n            current = (i == 0) ? x : Math.max(x, current + x);\n            best = Math.max(best, current);\n        }\n        System.out.println(best);\n    }\n}\n`,
  },
  'valid-palindrome-number': {
    python: `x = input().strip()\nprint("true" if not x.startswith("-") and x == x[::-1] else "false")\n`,
    cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    string x; cin >> x;\n    string reversed = x;\n    reverse(reversed.begin(), reversed.end());\n    cout << ((x[0] != '-' && x == reversed) ? "true" : "false") << '\\n';\n}\n`,
    java: `import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        String x = new Scanner(System.in).next();\n        String reversed = new StringBuilder(x).reverse().toString();\n        System.out.println(!x.startsWith("-") && x.equals(reversed) ? "true" : "false");\n    }\n}\n`,
  },
  'gcd-calculator': {
    python: `import math\na, b = map(int, input().split())\nprint(math.gcd(a, b))\n`,
    cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    long long a, b; cin >> a >> b;\n    cout << gcd(a, b) << '\\n';\n}\n`,
    java: `import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        long a = sc.nextLong(), b = sc.nextLong();\n        a = Math.abs(a); b = Math.abs(b);\n        while (b != 0) { long t = a % b; a = b; b = t; }\n        System.out.println(a);\n    }\n}\n`,
  },
  fizzbuzz: {
    python: `n = int(input())\nfor i in range(1, n + 1):\n    if i % 15 == 0:\n        print("FizzBuzz")\n    elif i % 3 == 0:\n        print("Fizz")\n    elif i % 5 == 0:\n        print("Buzz")\n    else:\n        print(i)\n`,
    cpp: `#include <bits/stdc++.h>\nusing namespace std;\n\nint main() {\n    int n; cin >> n;\n    for (int i = 1; i <= n; ++i) {\n        if (i % 15 == 0) cout << "FizzBuzz";\n        else if (i % 3 == 0) cout << "Fizz";\n        else if (i % 5 == 0) cout << "Buzz";\n        else cout << i;\n        cout << '\\n';\n    }\n}\n`,
    java: `import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        int n = new Scanner(System.in).nextInt();\n        for (int i = 1; i <= n; i++) {\n            if (i % 15 == 0) System.out.println("FizzBuzz");\n            else if (i % 3 == 0) System.out.println("Fizz");\n            else if (i % 5 == 0) System.out.println("Buzz");\n            else System.out.println(i);\n        }\n    }\n}\n`,
  },
};

export function starterFor(problemSlug, language) {
  return problemSolutions[problemSlug]?.[language] || templates[language] || templates.python;
}
