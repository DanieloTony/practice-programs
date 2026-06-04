import Link from 'next/link';
import { Button } from '@/components/ui/button';

export default function Home() {
  return (
    <div className="flex flex-col items-center justify-center min-h-screen py-2 px-4 sm:px-6 lg:px-8">
      <main className="flex flex-col items-center justify-center w-full flex-1 px-20 text-center">
        <h1 className="text-6xl font-bold mb-8">
          Welcome to <span className="text-blue-600">PKOS</span>
        </h1>

        <p className="mt-3 text-2xl mb-8">
          Your Personal Knowledge OS RAG System
        </p>

        <div className="flex space-x-4">
          <Link href="/login" passHref>
            <Button variant="default">Login</Button>
          </Link>
          <Link href="/register" passHref>
            <Button variant="outline">Register</Button>
          </Link>
        </div>
      </main>
    </div>
  );
}
