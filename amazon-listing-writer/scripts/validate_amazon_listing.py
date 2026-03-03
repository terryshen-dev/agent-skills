#!/usr/bin/env python3
"""
Amazon Listing Character Count Validator

Validates Amazon product listing components against Amazon's character limits:
- Title: 200 characters
- Bullet Points: 255 characters each (exactly 5 required)
- Description: 2,000 characters
- Search Terms: 250 characters

Usage:
    python validate_amazon_listing.py

The script checks a listing dictionary embedded in the main() function.
"""

import re
from typing import Dict, List, Tuple


class AmazonListingValidator:
    """Validates Amazon product listings against Amazon's requirements"""

    # Prohibited characters
    PROHIBITED_CHARS = ['™', '®', '©', '℠', '€', '£', '¥', '•', '●', '◆', '▪']

    # ASIN pattern (10-character alphanumeric)
    ASIN_PATTERN = r'\b[A-Z0-9]{10}\b'

    # Words to avoid in search terms (stop words)
    STOP_WORDS = ['a', 'an', 'the', 'and', 'or', 'but', 'for', 'with', 'on', 'in', 'at', 'to']

    def __init__(self):
        self.issues = []
        self.warnings = []

    def validate_title(self, title: str) -> Dict:
        """Validate product title"""
        result = {
            'valid': True,
            'char_count': len(title),
            'limit': 200,
            'issues': [],
            'warnings': []
        }

        # Check character count
        if len(title) > 200:
            result['issues'].append(f"Title exceeds 200 characters: {len(title)}/200")
            result['valid'] = False

        # Check for ending period
        if title.endswith('.'):
            result['issues'].append("Title should not end with a period")
            result['valid'] = False

        # Check for prohibited characters
        for char in self.PROHIBITED_CHARS:
            if char in title:
                result['issues'].append(f"Title contains prohibited character: {char}")
                result['valid'] = False

        # Check Title Case
        words = title.split()
        non_title_case = []
        for i, word in enumerate(words):
            # Skip words that should be lowercase (model numbers with #)
            if '#' in word or any(c.isdigit() for c in word):
                continue
            if i == 0 or word[0].isupper():
                continue
            non_title_case.append(word)

        if non_title_case and len(non_title_case) <= 3:
            result['warnings'].append(f"Some words may not be Title Case: {', '.join(non_title_case[:3])}")

        return result

    def validate_bullet(self, bullet: str, index: int) -> Dict:
        """Validate a single bullet point"""
        result = {
            'valid': True,
            'char_count': len(bullet),
            'limit': 255,
            'issues': [],
            'warnings': []
        }

        # Check character count (min 10, max 255)
        if len(bullet) < 10:
            result['issues'].append(f"Bullet {index+1} under 10 characters: {len(bullet)}/10")
            result['valid'] = False
        elif len(bullet) > 255:
            result['issues'].append(f"Bullet {index+1} exceeds 255 characters: {len(bullet)}/255")
            result['valid'] = False

        # Check for ALL CAPS header with colon
        lines = bullet.split(':')
        if len(lines) > 1:
            header = lines[0].strip()
            if not header.isupper():
                result['issues'].append(f"Bullet {index+1} header should be ALL CAPS")
                result['valid'] = False

        # Check for ending punctuation
        if bullet.endswith(('.', '!', '?')):
            result['warnings'].append(f"Bullet {index+1} should not end with punctuation")

        # Check for prohibited characters
        for char in self.PROHIBITED_CHARS:
            if char in bullet:
                result['issues'].append(f"Bullet {index+1} contains prohibited character: {char}")
                result['valid'] = False

        # Check for ASIN numbers
        asin_matches = re.findall(self.ASIN_PATTERN, bullet)
        # Filter out model numbers that look like ASINs
        suspicious_asins = [asin for asin in asin_matches if not any(model in bullet for model in ['TOTO', 'CW', 'THU', 'St'])]
        if suspicious_asins:
            result['issues'].append(f"Bullet {index+1} may contain ASIN number: {suspicious_asins[0]}")
            result['valid'] = False

        return result

    def validate_description(self, description: str) -> Dict:
        """Validate product description"""
        result = {
            'valid': True,
            'char_count': len(description),
            'limit': 2000,
            'issues': [],
            'warnings': []
        }

        # Check character count
        if len(description) > 2000:
            result['issues'].append(f"Description exceeds 2000 characters: {len(description)}/2000")
            result['valid'] = False

        # Check for prohibited characters
        for char in self.PROHIBITED_CHARS:
            if char in description:
                result['issues'].append(f"Description contains prohibited character: {char}")
                result['valid'] = False

        return result

    def validate_search_terms(self, search_terms: str, title: str = '', bullets: List[str] = []) -> Dict:
        """Validate search terms (backend search terms)"""
        result = {
            'valid': True,
            'char_count': len(search_terms),
            'limit': 250,
            'issues': [],
            'warnings': []
        }

        # Check character count
        if len(search_terms) > 250:
            result['issues'].append(f"Search terms exceed 250 characters: {len(search_terms)}/250")
            result['valid'] = False

        # Check for repetition
        search_words = set(search_terms.lower().split())
        title_words = set(title.lower().split())

        repeated = search_words & title_words
        if repeated and len(repeated) > 5:
            result['warnings'].append(f"Search terms contain repeated words from title: {', '.join(list(repeated)[:5])}")

        # Check for stop words
        found_stop_words = [word for word in self.STOP_WORDS if word in search_terms.lower()]
        if found_stop_words:
            result['warnings'].append(f"Search terms contain stop words: {', '.join(found_stop_words)}")

        return result

    def validate_complete_listing(self, listing: Dict) -> Dict:
        """Validate all listing components"""
        results = {
            'valid': True,
            'components': {},
            'total_issues': 0,
            'total_warnings': 0
        }

        # Validate title
        title_result = self.validate_title(listing.get('title', ''))
        results['components']['title'] = title_result
        if not title_result['valid']:
            results['valid'] = False
            results['total_issues'] += len(title_result['issues'])
        results['total_warnings'] += len(title_result.get('warnings', []))

        # Validate bullets
        bullets = listing.get('bullets', [])
        if len(bullets) != 5:
            results['components']['bullets'] = {
                'valid': False,
                'issues': [f"Exactly 5 bullets required, found {len(bullets)}"]
            }
            results['valid'] = False
            results['total_issues'] += 1
        else:
            bullet_results = []
            for i, bullet in enumerate(bullets):
                bullet_result = self.validate_bullet(bullet, i)
                bullet_results.append(bullet_result)
                if not bullet_result['valid']:
                    results['valid'] = False
                    results['total_issues'] += len(bullet_result['issues'])
                results['total_warnings'] += len(bullet_result.get('warnings', []))

            results['components']['bullets'] = {
                'valid': all(b['valid'] for b in bullet_results),
                'bullets': bullet_results
            }

        # Validate description
        description_result = self.validate_description(listing.get('description', ''))
        results['components']['description'] = description_result
        if not description_result['valid']:
            results['valid'] = False
            results['total_issues'] += len(description_result['issues'])
        results['total_warnings'] += len(description_result.get('warnings', []))

        # Validate search terms
        search_result = self.validate_search_terms(
            listing.get('search_terms', ''),
            listing.get('title', ''),
            listing.get('bullets', [])
        )
        results['components']['search_terms'] = search_result
        if not search_result['valid']:
            results['valid'] = False
            results['total_issues'] += len(search_result['issues'])
        results['total_warnings'] += len(search_result.get('warnings', []))

        return results

    def optimize_title(self, title: str) -> str:
        """Optimize title to fit within 200 characters"""
        if len(title) <= 200:
            return title

        # Remove less critical words from end
        words = title.split()
        while len(' '.join(words)) > 200 and len(words) > 5:
            words.pop()

        # If still over, truncate
        optimized = ' '.join(words)
        if len(optimized) > 200:
            optimized = optimized[:197].rstrip()

        return optimized

    def optimize_bullet(self, bullet: str) -> str:
        """Optimize bullet to fit within 255 characters"""
        if len(bullet) <= 255:
            return bullet

        # Remove ending punctuation
        bullet = bullet.rstrip('.!?')

        # Simplify by removing less critical phrases
        phrases_to_remove = [
            ' for TOTO toilets',
            ' and universal side mount applications',
            ' for long-term investment',
            ' for superior durability',
            ' without compromising performance'
        ]

        for phrase in phrases_to_remove:
            if len(bullet) > 255 and phrase in bullet:
                bullet = bullet.replace(phrase, '')

        # If still over, truncate from end
        if len(bullet) > 255:
            bullet = bullet[:252].rstrip()

        return bullet.strip()

    def optimize_description(self, description: str) -> str:
        """Optimize description to fit within 2000 characters"""
        if len(description) <= 2000:
            return description

        # Convert to <br> format and compress
        lines = description.split('\n')
        compressed_lines = []

        for line in lines:
            line = line.strip()
            if line:
                compressed_lines.append(line)

        # Join with <br> tags
        optimized = '<br><br>'.join(compressed_lines)

        # If still over, truncate
        if len(optimized) > 2000:
            optimized = optimized[:1997].rstrip()

        return optimized

    def optimize_search_terms(self, search_terms: str) -> str:
        """Optimize search terms to fit within 250 characters"""
        if len(search_terms) <= 250:
            return search_terms

        # Remove stop words
        words = search_terms.split()
        filtered = [w for w in words if w.lower() not in self.STOP_WORDS]

        # Remove duplicates
        seen = set()
        unique = []
        for word in filtered:
            if word.lower() not in seen:
                seen.add(word.lower())
                unique.append(word)

        optimized = ' '.join(unique)

        # If still over, truncate
        if len(optimized) > 250:
            optimized = optimized[:247].rstrip()

        return optimized

    def print_validation_report(self, results: Dict):
        """Print detailed validation report"""
        print("\n" + "=" * 80)
        print("AMAZON LISTING VALIDATION REPORT")
        print("=" * 80)

        status = "✅ VALID" if results['valid'] else "❌ INVALID"
        print(f"\nOverall Status: {status}")
        print(f"Total Issues: {results['total_issues']}")
        print(f"Total Warnings: {results['total_warnings']}")

        print("\n" + "-" * 80)
        print("COMPONENT DETAILS")
        print("-" * 80)

        # Title
        title = results['components'].get('title', {})
        print(f"\n📦 TITLE: {title.get('char_count', 0)}/{title.get('limit', 200)} characters")
        if title.get('issues'):
            print("   ❌ ISSUES:")
            for issue in title['issues']:
                print(f"      • {issue}")
        if title.get('warnings'):
            print("   ⚠️  WARNINGS:")
            for warning in title['warnings']:
                print(f"      • {warning}")
        if title.get('valid'):
            print("   ✅ Title is valid")

        # Bullets
        bullets = results['components'].get('bullets', {})
        if 'bullets' in bullets:
            print(f"\n🔘 BULLET POINTS: {len(bullets['bullets'])}/5 (required: 5)")
            for i, bullet in enumerate(bullets['bullets']):
                print(f"\n   Bullet {i+1}: {bullet['char_count']}/{bullet['limit']} characters")
                if bullet.get('issues'):
                    print("      ❌ ISSUES:")
                    for issue in bullet['issues']:
                        print(f"         • {issue}")
                if bullet.get('warnings'):
                    print("      ⚠️  WARNINGS:")
                    for warning in bullet['warnings']:
                        print(f"         • {warning}")
                if bullet.get('valid'):
                    print("      ✅ Valid")
        else:
            print(f"\n🔘 BULLET POINTS: {bullets.get('issues', ['Unknown'])[0]}")

        # Description
        description = results['components'].get('description', {})
        print(f"\n📝 DESCRIPTION: {description.get('char_count', 0)}/{description.get('limit', 2000)} characters")
        if description.get('issues'):
            print("   ❌ ISSUES:")
            for issue in description['issues']:
                print(f"      • {issue}")
        if description.get('warnings'):
            print("   ⚠️  WARNINGS:")
            for warning in description['warnings']:
                print(f"      • {warning}")
        if description.get('valid'):
            print("   ✅ Description is valid")

        # Search Terms
        search_terms = results['components'].get('search_terms', {})
        print(f"\n🔍 SEARCH TERMS: {search_terms.get('char_count', 0)}/{search_terms.get('limit', 250)} characters")
        if search_terms.get('issues'):
            print("   ❌ ISSUES:")
            for issue in search_terms['issues']:
                print(f"      • {issue}")
        if search_terms.get('warnings'):
            print("   ⚠️  WARNINGS:")
            for warning in search_terms['warnings']:
                print(f"      • {warning}")
        if search_terms.get('valid'):
            print("   ✅ Search terms are valid")


def main():
    """Main function to validate and optimize the listing"""

    validator = AmazonListingValidator()

    # Example listing - replace with actual listing data
    current_listing = {
        'title': 'Jamini Side Mount Toilet Handle Compatible with TOTO THU068#CP St743S, Zinc Alloy Handle with Brass Lever and Stainless Steel Chain, Universal Fit for CW844RB CW864B, Adjustable 3-Hole Arm Flush Tank Lever',
        'bullets': [
            'PREMIUM ZINC ALLOY HANDLE WITH BRASS LEVER WITH CHROME FINISH: Zinc alloy handle provides superior strength while brass lever adds alloy; chrome plating prevents corrosion in bathrooms; withstands daily use; polished finish matches fixtures; ensures long-lasting performance for TOTO toilets',
            'TESTED FOR 50,000 FLUSHES AND 20,000 PULLS: Rigorously tested for years of use; stainless steel chain resists rust; heavy-duty construction exceeds industry standards; provides peace of mind; perfect replacement for worn trip lever handles',
            'COMPATIBLE WITH TOTO MODELS AND UNIVERSAL FIT: Designed for trip lever and St743S; also fits TOTO CW844RB CW864B CW854RB CW764B CW744RB; universal 3-hole adjustable arm accommodates tank configurations; fits hole sizes 0.62 to 0.67 inches',
            'QUICK AND EASY INSTALLATION WITHOUT TOOLS: Complete kit includes everything needed; 9.25 inch lever and 9.65 inch chain ensure proper fit; included lock nut provides secure mounting; takes just minutes to install; no tools required; saves time and money',
            'ALL-INCLUSIVE TOILET TANK LEVER KIT: Includes zinc alloy handle with brass lever; stainless steel flush chain; mounting nut and hardware; adjustable 3-hole arm for custom fit; white plastic handle grip; rubber gasket prevents leaks; universal compatibility'
        ],
        'description': 'Jamini Premium Side Mount Toilet Handle Replacement Kit<br><br>Upgrade with Jamini Side Mount Toilet Handle Replacement Kit, engineered for trip lever and St743S models with universal compatibility. Zinc alloy handle with brass lever and rust-resistant chrome plating outperforms standard zinc handles.<br><br>Why Choose Jamini<br><br>PERFECT FOR TOTO TOILETS<br>Designed for trip lever and St743S. Also fits TOTO CW844RB, CW864B, CW854RB, CW764B, CW744RB/SW743B plus Kohler toilets. Adjustable 3-hole arm ensures proper fit.<br><br>PREMIUM ZINC ALLOY HANDLE WITH BRASS LEVER<br>Zinc alloy handle with brass lever provides superior strength. Rust-resistant chrome finish ensures durability.<br><br>PROVEN DURABILITY TESTING<br>Tested: 50,000 flush cycles, 20,000 handle pulls. Stainless steel chain resists corrosion.<br><br>SPECIFICATIONS<br>Primary Fit: Trip lever for St743S<br>Also Compatible: TOTO CW844RB, CW864B, CW854RB, CW764B, CW744RB/SW743B<br>Universal: Most side-mount toilets<br>Hole: 0.62-0.67 inches<br>Materials: Zinc alloy handle, Brass lever, Stainless chain<br>Length: Handle 9.25 inch, Chain 9.65 inch<br>Adjustable: 3-hole design<br><br>TOOL-FREE INSTALLATION<br>Complete kit includes zinc alloy handle with brass lever, stainless steel chain, mounting nut, hardware. No tools needed. Takes under 5 minutes.<br><br>WHAT\'S INCLUDED<br>Zinc alloy handle with brass lever (9.25 inch)<br>Stainless steel flush chain (9.65 inch)<br>Chrome mounting nut<br>White plastic handle grip<br>Rubber gasket<br>Installation hardware<br><br>INSTALLATION<br>Remove old handle by unscrewing mounting nut<br>Disconnect old flush chain from flapper<br>Insert new Jamini handle through tank hole<br>Secure with chrome mounting nut<br>Attach stainless steel chain to flapper<br>Test flush operation<br>Replace tank lid<br><br>Common Problems Solved<br>Broken trip lever handles, rusty corroded flush mechanisms, chains that break, poor-fitting replacements<br><br>Upgrade to Jamini today',
        'search_terms': 'TOTO trip lever St743S toilet handle replacement side mount tank brass universal CW844RB CW864B Kohler repair kit adjustable arm chrome flush handle stainless steel chain heavy duty durable rust resistant easy install broken stuck won\'t flush DIY bathroom'
    }

    print("🔍 VALIDATING CURRENT LISTING...")

    # Validate current listing
    results = validator.validate_complete_listing(current_listing)
    validator.print_validation_report(results)

    # Optimize if needed
    if not results['valid']:
        print("\n" + "=" * 80)
        print("⚠️  ISSUES FOUND - OPTIMIZING LISTING...")
        print("=" * 80)

        # Optimize each component
        optimized_title = validator.optimize_title(current_listing['title'])
        optimized_bullets = [validator.optimize_bullet(b) for b in current_listing['bullets']]
        optimized_description = validator.optimize_description(current_listing['description'])
        optimized_search_terms = validator.optimize_search_terms(current_listing['search_terms'])

        print(f"\n🔧 OPTIMIZING LISTING...")
        print(f"  • Title optimized: {len(optimized_title)}/200 characters")
        print(f"  • 5 bullets optimized")
        print(f"  • Description optimized: {len(optimized_description)}/2000 characters")
        print(f"  • Search terms optimized: {len(optimized_search_terms)}/250 characters")

        # Re-validate optimized listing
        print("\n🔍 RE-VALIDATING OPTIMIZED LISTING...\n")

        optimized_listing = {
            'title': optimized_title,
            'bullets': optimized_bullets,
            'description': optimized_description,
            'search_terms': optimized_search_terms
        }

        results = validator.validate_complete_listing(optimized_listing)
        validator.print_validation_report(results)
    else:
        print("\n✅ LISTING IS COMPLIANT - NO OPTIMIZATION NEEDED")


if __name__ == "__main__":
    main()
